import time
import io
import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import fitz  # PyMuPDF
from app.core.config import EXTRACTED_TMP_DIR
import numpy as np
from paddleocr import PaddleOCR
from PIL import Image

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# PaddleOCR configuration
# ---------------------------------------------------------------------------
# PaddleOCR is a pure-Python package - unlike pytesseract, there is no
# external binary to locate on PATH. Model weights are downloaded
# automatically on first use (cached under ~/.paddlex/official_models or
# $PADDLEOCR_HOME) - make sure that cache is warmed in production so the
# first real request doesn't pay a cold-download cost.
#
# 300 DPI is the accuracy sweet spot on typeset documents (contracts,
# forms, letters). Going higher mostly costs time, not accuracy. Unchanged
# from the previous implementation - this only affects how pages are
# rasterized by PyMuPDF, not the recognition engine itself.
OCR_DPI = int(os.environ.get("OCR_DPI", "300"))
OCR_LANG = os.environ.get("OCR_LANG", "eng")

# New, additive env var - defaults to CPU. Did not exist under the
# Tesseract implementation, so it has no effect on existing deployments
# unless explicitly set.
OCR_DEVICE = os.environ.get("OCR_DEVICE", "gpu")

# Maps Tesseract-style language codes (as OCR_LANG has always been set,
# e.g. "eng") to PaddleOCR's short codes. Values already in PaddleOCR's
# format pass through unchanged via the .get() fallback.
_OCR_LANG_TO_PADDLE = {
    "eng": "en",
}

# Shared PaddleOCR engine singleton. PaddleOCR's constructor loads several
# model weight files - initializing it more than once per process wastes
# memory and startup time, so this module owns the single instance and
# pdf_extractor.py imports the getter below instead of creating its own.
_paddleocr_engine: Optional[PaddleOCR] = None


_paddleocr_engine: Optional[PaddleOCR] = None


def _get_paddleocr_engine() -> PaddleOCR:
    global _paddleocr_engine

    if _paddleocr_engine is None:

        start = time.perf_counter()

        # enable_mkldnn=False works around a known paddlepaddle 3.3.x bug
        _paddleocr_engine = PaddleOCR(
            lang=_OCR_LANG_TO_PADDLE.get(OCR_LANG, OCR_LANG),
            device=OCR_DEVICE,

            # Keep this OFF because of the PaddlePaddle 3.3.x bug
            enable_mkldnn=False,

        )

        print(f"Engine initialized in {time.perf_counter() - start:.2f} sec")

    return _paddleocr_engine


def _check_paddleocr_available() -> None:
    """
    Fails fast with a clear error message if the PaddleOCR engine can't be
    initialized on this machine, instead of letting an opaque error surface
    deep inside predict().
    """
    try:
        _get_paddleocr_engine()
    except Exception as e:
        raise RuntimeError(
            "PaddleOCR engine could not be initialized on this machine. "
            "Verify that paddlepaddle and paddleocr are installed and "
            "compatible (see installation instructions provided alongside "
            "this file)."
        ) from e


def _poly_to_bbox(poly) -> List[float]:
    """Converts a PaddleOCR quadrilateral polygon into an axis-aligned
    [left, top, width, height] box, matching the box schema confidence_details
    has always used. Only used as a fallback when rec_boxes isn't present."""
    xs = [float(pt[0]) for pt in poly]
    ys = [float(pt[1]) for pt in poly]
    left, top = min(xs), min(ys)
    return [left, top, max(xs) - left, max(ys) - top]


def _extract_lines_from_result(res) -> Tuple[List[str], List[float], List[List[float]]]:
    """
    Normalizes one PaddleOCR OCRResult into parallel lists of
    (text, confidence, bbox[left, top, width, height]).

    Uses the fields verified against this project's installed
    paddleocr==3.7.0: rec_texts, rec_scores, rec_boxes, rec_polys.
    rec_boxes is already axis-aligned ([x1, y1, x2, y2]); rec_polys is used
    only as a fallback if rec_boxes is unexpectedly absent.
    """
    texts = list(res.get("rec_texts", []) or [])
    scores = list(res.get("rec_scores", []) or [])
    boxes_raw = res.get("rec_boxes")
    polys_raw = res.get("rec_polys")

    bboxes: List[List[float]] = []
    for i in range(len(texts)):
        if boxes_raw is not None and i < len(boxes_raw):
            x1, y1, x2, y2 = boxes_raw[i]
            bboxes.append([float(x1), float(y1), float(x2) - float(x1), float(y2) - float(y1)])
        elif polys_raw is not None and i < len(polys_raw):
            bboxes.append(_poly_to_bbox(polys_raw[i]))
        else:
            bboxes.append([0.0, 0.0, 0.0, 0.0])

    return texts, scores, bboxes


def _sort_reading_order(texts: List[str], scores: List[float], bboxes: List[List[float]]):
    """
    Explicitly sorts detected text lines top-to-bottom, then left-to-right,
    using each line's bounding box, rather than relying on PaddleOCR's own
    returned order - reading order matters too much for legal documents to
    leave to the engine's internal ordering.

    Coordinates are rounded to whole pixels before comparison so that
    trivial sub-pixel float differences between two lines that are
    visually on the same row/column don't cause an unstable sort order.
    """
    combined = list(zip(bboxes, texts, scores))
    combined.sort(key=lambda item: (round(item[0][1]), round(item[0][0])))  # top, then left
    return combined


def ocr_page(page: fitz.Page) -> str:
    """
    Runs PaddleOCR on a single page and returns its recognized text in
    reading order (top-to-bottom, then left-to-right).

    This is the single shared per-page OCR routine - both perform_ocr_on_pdf
    (whole-document OCR) and pdf_extractor.py (per-page OCR for pages with
    scanned content) call this instead of each rendering/predicting/sorting
    independently.

    Note: this intentionally does not return per-line confidence data.
    The old whole-document OCR path collected a `confidence_details`
    structure (per-line text/confidence/box); that granularity added
    complexity that nothing downstream consumed, so it was dropped in favor
    of a single plain-text return. If per-line confidence is needed again,
    `_extract_lines_from_result`'s `scores` list already carries it - it
    would just need to be threaded back out of this function.
    """
    _check_paddleocr_available()
    engine = _get_paddleocr_engine()

    # Standard PDF resolution is 72 DPI -> zoom ratio = OCR_DPI / 72
    zoom = OCR_DPI / 72
    matrix = fitz.Matrix(zoom, zoom)

    # Render directly to grayscale - marginally faster and avoids an extra
    # PIL conversion step (converted back to RGB below, since PaddleOCR's
    # models expect 3 channels).
    pix = page.get_pixmap(matrix=matrix, colorspace=fitz.csGRAY)
    img_bytes = pix.tobytes("png")
    image = Image.open(io.BytesIO(img_bytes))
    image_np = np.array(image.convert("RGB"))

    logger.info("OCR page render size: %dx%d", image.width, image.height)

    start = time.perf_counter()
    results = engine.predict(image_np)
    logger.info("PaddleOCR finished in %.2f sec", time.perf_counter() - start)

    res = results[0] if results else {}
    texts, scores, bboxes = _extract_lines_from_result(res)

    # Explicit reading-order sort rather than PaddleOCR's own returned
    # order - reading order matters too much for legal documents to leave
    # to the engine's internal ordering.
    ordered = _sort_reading_order(texts, scores, bboxes)

    lines = [text.strip() for _, text, _ in ordered if text.strip()]
    return "\n".join(lines).strip()


def ocr_image_file(image_path: Path) -> str:
    """
    Runs PaddleOCR directly on an image file.
    """
    _check_paddleocr_available()
    engine = _get_paddleocr_engine()

    image = Image.open(image_path).convert("RGB")
    image_np = np.array(image)

    logger.info("OCR image size: %dx%d", image.width, image.height)

    start = time.perf_counter()
    results = engine.predict(image_np)
    logger.info("PaddleOCR (Image) finished in %.2f sec", time.perf_counter() - start)

    res = results[0] if results else {}
    texts, scores, bboxes = _extract_lines_from_result(res)

    ordered = _sort_reading_order(texts, scores, bboxes)

    lines = [text.strip() for _, text, _ in ordered if text.strip()]
    return "\n".join(lines).strip()


def perform_ocr_on_pdf(pdf_path: Path, filename_prefix: str) -> Tuple[str, int, str, List[Dict[str, Any]]]:
    """
    Runs OCR on every page of a PDF using PaddleOCR, via the shared
    ocr_page() helper above.

    Saves extracted text to backend/extracted/<filename_prefix>.txt as UTF-8.

    Returns:
        Tuple[relative_txt_path, page_count, extraction_status, confidence_details]
        Statuses: 'TEXT_EXTRACTED', 'FAILED'

    Notes:
        - Signature is unchanged from the previous implementation for any
          external caller that still depends on it. confidence_details is
          now always an empty list, since ocr_page() no longer collects
          per-line confidence data (see its docstring).
    """
    extracted_dir = EXTRACTED_TMP_DIR
    extracted_dir.mkdir(parents=True, exist_ok=True)

    txt_filename = f"{filename_prefix}.txt"
    destination_txt_path = extracted_dir / txt_filename
    relative_txt_path = str(destination_txt_path)

    confidence_details: List[Dict[str, Any]] = []

    try:
        doc = fitz.open(pdf_path)
        page_count = len(doc)

        full_extracted_pages: List[str] = []

        for page_num in range(page_count):
            page = doc.load_page(page_num)
            page_text = ocr_page(page)
            if page_text:
                full_extracted_pages.append(page_text)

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