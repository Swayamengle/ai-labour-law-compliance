import logging
import re
import unicodedata

logger = logging.getLogger(__name__)

# --- Regex patterns (compiled once at import time for performance) ---------

# Null bytes occasionally leak in from PDF/OCR extraction.
_NULL_CHAR_PATTERN = re.compile(r"\x00")

# Trailing whitespace (spaces/tabs) at the end of a line, not touching the
# newline character itself.
_TRAILING_WHITESPACE_PATTERN = re.compile(r"[ \t]+(?=\n)")

# Trailing whitespace at the very end of the string (no following newline).
_TRAILING_WHITESPACE_EOF_PATTERN = re.compile(r"[ \t]+$")

# Three or more consecutive newlines (i.e. two or more blank lines) collapse
# down to exactly one blank line (two newlines), preserving paragraph breaks
# without letting large OCR gaps balloon the text.
_MULTI_BLANK_LINE_PATTERN = re.compile(r"\n{3,}")

# Repeated spaces/tabs within a line (common OCR artifact from misread
# character spacing). Does not touch newlines, so paragraph structure is
# untouched.
_MULTI_SPACE_PATTERN = re.compile(r"[ \t]{2,}")

# Other Unicode whitespace/control characters that sometimes appear in OCR
# output (e.g. form feed, vertical tab) but are not meaningful for legal
# text. Newlines and standard spaces are excluded.
_STRAY_CONTROL_CHARS_PATTERN = re.compile(r"[\x0b\x0c\x1c-\x1f]")

# Words split by OCR across a newline.
# Example:
# co
# ntract
# ->
# contract
_BROKEN_WORD_PATTERN = re.compile(
    r"([A-Za-z]{2,})\n([a-z]{2,})"
)

# Standalone page numbers like:
# Page 1
# Page 12
_PAGE_NUMBER_PATTERN = re.compile(
    r"^\s*Page\s+\d+\s*$",
    re.MULTILINE,
)


def _normalize_unicode(text: str) -> str:
    """
    Normalize Unicode characters into a canonical form.
    Fixes ligatures like ﬁ -> fi and ﬂ -> fl.
    """
    return unicodedata.normalize("NFKC", text)

def _normalize_line_endings(text: str) -> str:
    """
    Normalize Windows (\\r\\n) and old Mac (\\r) line endings to Unix (\\n).
    """
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")
    return text


def _remove_null_characters(text: str) -> str:
    """Strip NUL characters that can appear in malformed PDF/OCR text."""
    return _NULL_CHAR_PATTERN.sub("", text)


def _remove_stray_control_characters(text: str) -> str:
    """Remove non-printable control characters aside from newline/tab."""
    return _STRAY_CONTROL_CHARS_PATTERN.sub("", text)

def _repair_broken_words(text: str) -> str:
    """
    Join words split across lines by OCR.

    Example:

    co
    ntract

    becomes

    contract
    """
    return _BROKEN_WORD_PATTERN.sub(r"\1\2", text)

def _remove_page_numbers(text: str) -> str:
    """
    Remove standalone page numbers.

    Example:

    Page 1
    Page 12
    """
    return _PAGE_NUMBER_PATTERN.sub("", text)


def _strip_trailing_whitespace(text: str) -> str:
    """
    Remove trailing spaces/tabs at the end of each line and at the end of
    the string, without touching leading whitespace (which can carry
    meaningful indentation for nested clauses, e.g. "    (a) ...").
    """
    text = _TRAILING_WHITESPACE_PATTERN.sub("", text)
    text = _TRAILING_WHITESPACE_EOF_PATTERN.sub("", text)
    return text


def _collapse_intra_line_spacing(text: str) -> str:
    """
    Collapse runs of 2+ spaces/tabs within a single line into one space.
    This targets OCR spacing artifacts (e.g. "Section   4.2") without
    affecting newlines or paragraph structure.
    """
    return _MULTI_SPACE_PATTERN.sub(" ", text)


def _collapse_blank_lines(text: str) -> str:
    """
    Collapse 3+ consecutive newlines (2+ blank lines) down to exactly one
    blank line. This preserves paragraph/clause separation while removing
    excessive vertical whitespace that OCR/PDF extraction sometimes emits.
    """
    return _MULTI_BLANK_LINE_PATTERN.sub("\n\n", text)


def clean_text(text: str) -> str:
    """
    Normalize raw extracted contract text (from PyMuPDF or Tesseract OCR)
    into a clean, consistent form suitable for downstream chunking and
    embedding.

    This function is intentionally conservative: it removes noise
    (null bytes, stray control characters, trailing whitespace, excessive
    blank lines, repeated inline spaces) while preserving everything that
    carries legal meaning:
        - paragraph / clause breaks
        - numbering ("1.", "2.", "a)", "(i)", etc.)
        - section headings
        - punctuation
        - original casing

    Args:
        text: Raw extracted text from the PDF/OCR pipeline. May be empty
            or None-like (falsy) input.

    Returns:
        A cleaned string. Returns an empty string if the input is empty
        or falsy.

    Example:
        >>> clean_text("Section 1.   Definitions\\r\\n\\r\\n\\r\\n1. Employee   ")
        'Section 1. Definitions\\n\\n1. Employee'
    """
    if not text:
        logger.debug("clean_text called with empty/falsy input; returning ''.")
        return ""

    cleaned = text

    cleaned = _normalize_unicode(cleaned)
    cleaned = _remove_null_characters(cleaned)
    cleaned = _normalize_line_endings(cleaned)
    cleaned = _repair_broken_words(cleaned)
    cleaned = _remove_page_numbers(cleaned)
    cleaned = _remove_stray_control_characters(cleaned)
    cleaned = _collapse_intra_line_spacing(cleaned)
    cleaned = _strip_trailing_whitespace(cleaned)
    cleaned = _collapse_blank_lines(cleaned)

    # Trim leading/trailing blank lines / whitespace from the document as a
    # whole, without affecting internal structure.
    cleaned = cleaned.strip("\n ")

    logger.debug(
        "clean_text: input_len=%d output_len=%d", len(text), len(cleaned)
    )

    return cleaned