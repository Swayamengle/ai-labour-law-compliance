import io
import logging
from pathlib import Path
from typing import Any, Dict, List, Tuple

import fitz  # PyMuPDF
import pytesseract
from PIL import Image

# Reuse OCR configuration from the existing OCR service
from app.services.ocr_service import OCR_LANG, _check_tesseract_available

logger = logging.getLogger(__name__)

# Project-relative extracted text directory
EXTRACTED_DIR = Path("extracted")

# Only verify Tesseract once
_tesseract_checked = False


def _ensure_tesseract_checked() -> None:
    """
    Lazily verifies the Tesseract installation.

    Fully digital PDFs should never require Tesseract.
    Therefore we only check the installation if we actually
    encounter an image block that needs OCR.
    """
    global _tesseract_checked

    if not _tesseract_checked:
        _check_tesseract_available()
        _tesseract_checked = True


def _extract_text_from_text_block(block: Dict[str, Any]) -> str:
    """
    Extract plain text from a PyMuPDF text block while
    preserving line breaks.
    """

    lines: List[str] = []

    for line in block.get("lines", []):

        spans = line.get("spans", [])

        text = "".join(
            span.get("text", "")
            for span in spans
        ).strip()

        if text:
            lines.append(text)

    return "\n".join(lines)


def _ocr_image_bytes(image_bytes: bytes) -> str:
    """
    OCR a single embedded image block.

    Returns an empty string if OCR fails so that
    one bad image never breaks extraction for the
    whole page.
    """

    try:

        _ensure_tesseract_checked()

        image = Image.open(io.BytesIO(image_bytes))

        text = pytesseract.image_to_string(
            image,
            lang=OCR_LANG,
            config="--oem 3 --psm 6",
        )

        return text.strip()

    except Exception:

        logger.exception(
            "OCR failed for embedded image block."
        )

        return ""


def _extract_page_hybrid(page: fitz.Page) -> str:
    """
    Hybrid extraction.

    Every page is processed block-by-block.

    Digital text blocks:
        extracted directly.

    Image blocks:
        OCR'd individually.

    Finally both are merged back together
    according to their original layout.
    """

    page_dict = page.get_text("dict")

    ordered_blocks: List[Dict[str, Any]] = []

    for block in page_dict.get("blocks", []):

        block_type = block.get("type")

        bbox = block.get(
            "bbox",
            (0, 0, 0, 0),
        )

        ##################################################
        # DIGITAL TEXT BLOCK
        ##################################################

        if block_type == 0:

            text = _extract_text_from_text_block(block)

            if text:

                ordered_blocks.append(
                    {
                        "bbox": bbox,
                        "text": text,
                        "source": "digital",
                    }
                )

        ##################################################
        # IMAGE BLOCK
        ##################################################

        elif block_type == 1:

            image_bytes = block.get("image")

            # -----------------------------------------------------------------
            # PyMuPDF compatibility
            #
            # Some PDFs / PyMuPDF versions expose the raw image bytes directly.
            # If they don't, we'll add an xref fallback later.
            # -----------------------------------------------------------------

            if not image_bytes:
                continue

            ocr_text = _ocr_image_bytes(image_bytes)

            if ocr_text:

                ordered_blocks.append(
                    {
                        "bbox": bbox,
                        "text": ocr_text,
                        "source": "ocr",
                    }
                )

    ##################################################
    # Preserve original reading order
    ##################################################

    ordered_blocks.sort(
        key=lambda block: (
            block["bbox"][1],
            block["bbox"][0],
        )
    )

    cleaned_text = [
        block["text"].strip()
        for block in ordered_blocks
        if block["text"].strip()
    ]

    return "\n\n".join(cleaned_text)

def extract_text_from_pdf(
    pdf_path: Path,
    filename_prefix: str,
) -> Tuple[str, int, str]:
    """
    Extract text from a PDF using a hybrid approach.

    Every page is processed individually.

    - Digital text is extracted using PyMuPDF.
    - Embedded image blocks are OCR'd.
    - Original reading order is preserved.

    Returns:
        Tuple[
            relative_text_file_path,
            page_count,
            extraction_status,
        ]
    """

    EXTRACTED_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    txt_filename = f"{filename_prefix}.txt"

    destination_txt_path = (
        EXTRACTED_DIR / txt_filename
    )

    relative_txt_path = str(
        Path("extracted") / txt_filename
    )

    try:

        doc = fitz.open(pdf_path)

        page_count = len(doc)

        full_document: List[str] = []

        ##################################################
        # Process every page
        ##################################################

        for page_number in range(page_count):

            page = doc.load_page(page_number)

            page_text = _extract_page_hybrid(page)

            if page_text.strip():

                full_document.append(page_text)

            else:

                logger.debug(
                    "No extractable text found on page %d.",
                    page_number + 1,
                )

        doc.close()

        ##################################################
        # Final cleanup
        ##################################################

        raw_text = "\n\n".join(
            full_document
        ).strip()

        clean_text = raw_text.replace(
            "\x00",
            "",
        )

        ##################################################
        # Save extracted text
        ##################################################

        if clean_text and len(clean_text) >= 10:

            with open(
                destination_txt_path,
                "w",
                encoding="utf-8",
            ) as f:

                f.write(clean_text)

            logger.info(
                "Hybrid extraction completed successfully. "
                "Pages=%d Characters=%d",
                page_count,
                len(clean_text),
            )

            return (
                relative_txt_path,
                page_count,
                "TEXT_EXTRACTED",
            )

        ##################################################
        # Nothing extracted
        ##################################################

        logger.warning(
            "No text extracted from PDF '%s'.",
            pdf_path,
        )

        with open(
            destination_txt_path,
            "w",
            encoding="utf-8",
        ) as f:

            f.write("")

        return (
            relative_txt_path,
            page_count,
            "NEEDS_OCR",
        )

    except Exception as e:

        logger.exception(
            "Hybrid extraction failed for '%s': %s",
            pdf_path,
            e,
        )

        with open(
            destination_txt_path,
            "w",
            encoding="utf-8",
        ) as f:

            f.write("")

        return (
            relative_txt_path,
            0,
            "FAILED",
        )