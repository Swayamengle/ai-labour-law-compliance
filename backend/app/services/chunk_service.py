import logging
from typing import List

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.services.text_cleaner import clean_text

logger = logging.getLogger(__name__)

# --- Defaults tuned for employment contracts --------------------------------
#
# chunk_size=800 / chunk_overlap=150 keeps each chunk roughly clause-sized
# (a few sentences to a short clause) while the overlap preserves enough
# surrounding context that a clause split across a chunk boundary is still
# retrievable from either neighboring chunk.
DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 200

# Separator hierarchy, ordered from "most preferred break point" to
# "least preferred". RecursiveCharacterTextSplitter tries each separator
# in order, only falling back to the next one if a piece is still larger
# than chunk_size after splitting on the current one.
#
#   "\n\n"   -> paragraph / clause breaks (highest priority: never split a
#               paragraph unless we have to)
#   "\n"     -> single line breaks (e.g. numbered sub-items on their own line)
#   ". "     -> sentence boundaries
#   "; "     -> clause-internal semicolon breaks, common in legal drafting
#   ", "     -> comma breaks, last resort before word-level splitting
#   " "      -> word boundaries
#   ""       -> hard character split (absolute last resort)
_LEGAL_SEPARATORS = ["\n\n", "\n", ". ", "; ", ", ", " ", ""]


def _build_splitter(
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> RecursiveCharacterTextSplitter:
    """
    Construct a RecursiveCharacterTextSplitter configured for legal
    contract text.

    Args:
        chunk_size: Target maximum characters per chunk.
        chunk_overlap: Number of overlapping characters between
            consecutive chunks, used to preserve context across
            clause boundaries.

    Returns:
        A configured RecursiveCharacterTextSplitter instance.
    """
    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=_LEGAL_SEPARATORS,
        length_function=len,
        is_separator_regex=False,
        keep_separator=True,
    )


def chunk_document(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> List[str]:
    """
    Clean and split raw extracted contract text into overlapping chunks
    ready for embedding.

    Internally calls clean_text() first, so callers should pass the raw
    text straight from the extraction/OCR pipeline - there is no need to
    pre-clean it.

    Args:
        text: Raw extracted contract text (from PyMuPDF or Tesseract OCR).
        chunk_size: Target maximum characters per chunk. Defaults to 800,
            a sensible size for clause-level retrieval granularity.
        chunk_overlap: Overlapping characters between consecutive chunks.
            Defaults to 150, enough to preserve context across a clause
            boundary without excessive duplication.

    Returns:
        A deterministic, ordered list of non-empty, whitespace-trimmed
        text chunks. Returns an empty list if the input text is empty or
        contains no meaningful content after cleaning.

    Raises:
        ValueError: If chunk_overlap is greater than or equal to
            chunk_size, since that configuration is invalid for
            RecursiveCharacterTextSplitter.
    """
    if chunk_overlap >= chunk_size:
        raise ValueError(
            f"chunk_overlap ({chunk_overlap}) must be smaller than "
            f"chunk_size ({chunk_size})."
        )

    cleaned = clean_text(text)
    
    print("=" * 80)
    print("RAW LENGTH:", len(text))
    print("CLEANED LENGTH:", len(cleaned))
    print("=" * 80)
    print(cleaned[:1000])
    print("=" * 80)

    if not cleaned:
        logger.warning("chunk_document called with empty text after cleaning.")
        return []

    splitter = _build_splitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)

    raw_chunks = splitter.split_text(cleaned)

    # Trim whitespace and drop any empty/whitespace-only chunks that can
    # result from splitting near paragraph boundaries.
    chunks = [chunk.strip() for chunk in raw_chunks]
    chunks = [chunk for chunk in chunks if chunk]

    # Merge tiny trailing chunks into the previous chunk.
    merged_chunks = []

    for chunk in chunks:
        if (
           merged_chunks
           and len(chunk) < 150
        ):
           merged_chunks[-1] += "\n\n" + chunk
        else:
           merged_chunks.append(chunk)

    chunks = merged_chunks

    logger.info(
        "chunk_document: input_len=%d chunk_count=%d chunk_size=%d chunk_overlap=%d",
        len(cleaned), len(chunks), chunk_size, chunk_overlap,
    )

    return chunks