import io
import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Tuple

import fitz  # PyMuPDF
import pytesseract
from PIL import Image

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Tesseract configuration
# ---------------------------------------------------------------------------
# pytesseract is only a thin Python wrapper - it calls out to the real
# `tesseract` binary, which must be installed separately on the machine
# (see installation instructions provided alongside this file).
#
# On Windows, the official installer does NOT always add tesseract.exe to
# PATH. To avoid "TesseractNotFoundError" in production, allow the path to
# be configured explicitly via an environment variable.
# Point directly to the installed Tesseract executable on Windows.
# Replace this path if Tesseract is installed elsewhere.
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

# 300 DPI is the accuracy sweet spot for Tesseract on typeset documents
# (contracts, forms, letters). Going higher mostly costs time, not accuracy.
OCR_DPI = int(os.environ.get("OCR_DPI", "300"))
OCR_LANG = os.environ.get("OCR_LANG", "eng")


def _check_tesseract_available() -> None:
    """
    Fails fast with a clear error message if the tesseract binary isn't
    installed/reachable, instead of letting pytesseract raise an opaque
    FileNotFoundError deep inside image_to_data().
    """
    try:
        pytesseract.get_tesseract_version()
    except Exception as e:
        raise RuntimeError(
            "Tesseract OCR engine binary was not found on this machine. "
            "pytesseract is only a wrapper - the `tesseract` executable must "
            "be installed separately and either be on PATH or pointed to via "
            "the TESSERACT_CMD environment variable."
        ) from e


def perform_ocr_on_pdf(pdf_path: Path, filename_prefix: str) -> Tuple[str, int, str, List[Dict[str, Any]]]:
    """
    Performs OCR fallback on a scanned PDF using Tesseract OCR, with pages
    rendered by PyMuPDF at 300 DPI.

    Saves extracted text to backend/extracted/<filename_prefix>.txt as UTF-8.

    Returns:
        Tuple[relative_txt_path, page_count, extraction_status, confidence_details]
        Statuses: 'TEXT_EXTRACTED', 'FAILED'

    Notes:
        - Signature and return contract are unchanged from the previous
          PaddleOCR implementation, so document_service.py requires no
          changes to call this function.
        - confidence_details keeps the same shape (per-page dicts with a
          "lines" list and "avg_confidence"), just populated from
          Tesseract's word-level confidence data instead of PaddleOCR's
          line-level output.
    """
    extracted_dir = Path("extracted")
    extracted_dir.mkdir(parents=True, exist_ok=True)

    txt_filename = f"{filename_prefix}.txt"
    destination_txt_path = extracted_dir / txt_filename
    relative_txt_path = str(Path("extracted") / txt_filename)

    confidence_details: List[Dict[str, Any]] = []

    try:
        _check_tesseract_available()

        doc = fitz.open(pdf_path)
        page_count = len(doc)

        full_extracted_pages: List[str] = []

        # Standard PDF resolution is 72 DPI -> zoom ratio = OCR_DPI / 72
        zoom = OCR_DPI / 72
        matrix = fitz.Matrix(zoom, zoom)

        for page_num in range(page_count):
            page = doc.load_page(page_num)
            # Render directly to grayscale - marginally faster for Tesseract
            # and avoids an extra PIL conversion step.
            pix = page.get_pixmap(matrix=matrix, colorspace=fitz.csGRAY)

            img_bytes = pix.tobytes("png")
            image = Image.open(io.BytesIO(img_bytes))

            # image_to_data returns word-level boxes + confidences in one pass,
            # which we roll up into page-level stats.
            data = pytesseract.image_to_data(
                image, lang=OCR_LANG, output_type=pytesseract.Output.DICT
            )

            words: List[str] = []
            word_confidences: List[Dict[str, Any]] = []

            for i, word in enumerate(data["text"]):
                clean_word = word.strip()
                if not clean_word:
                    continue

                try:
                    conf = float(data["conf"][i])
                except (TypeError, ValueError):
                    conf = -1.0

                if conf < 0:
                    # Tesseract emits -1 for structural/non-text regions
                    continue

                words.append(clean_word)
                word_confidences.append({
                    "text": clean_word,
                    "confidence": conf / 100.0,
                    "box": [
                        data["left"][i], data["top"][i],
                        data["width"][i], data["height"][i],
                    ],
                })

            page_text = pytesseract.image_to_string(
                 image,
                 lang=OCR_LANG,
                 config="--psm 3",
            ).strip()
            if page_text:
                full_extracted_pages.append(page_text)

            avg_conf = (
                sum(w["confidence"] for w in word_confidences) / len(word_confidences)
                if word_confidences else 0.0
            )

            confidence_details.append({
                "page": page_num + 1,
                "lines": word_confidences,
                "avg_confidence": avg_conf,
            })

        doc.close()

        combined_text = "\n\n".join(full_extracted_pages).strip()
        clean_text = combined_text.replace("\x00", "")

        if clean_text:
            with open(destination_txt_path, "w", encoding="utf-8") as f:
                f.write(clean_text)
            return relative_txt_path, page_count, "TEXT_EXTRACTED", confidence_details
        else:
            logger.warning(f"OCR completed for {pdf_path} but yielded 0 text.")
            with open(destination_txt_path, "w", encoding="utf-8") as f:
                f.write("")
            return relative_txt_path, page_count, "FAILED", confidence_details

    except Exception as e:
        logger.exception(f"OCR processing failed for {pdf_path}: {e}")
        with open(destination_txt_path, "w", encoding="utf-8") as f:
            f.write("")
        return relative_txt_path, 0, "FAILED", confidence_details
