import logging
import time
from pathlib import Path
from typing import Tuple

import fitz  # PyMuPDF

# Reuse the shared PaddleOCR engine and the per-page OCR routine from
# ocr_service.py, so pdf_extractor.py never renders/predicts on its own -
# there is exactly one place that owns OCR.
from app.core.config import EXTRACTED_TMP_DIR
from app.services.ocr_service import ocr_page, ocr_image_file

logger = logging.getLogger(__name__)

# Temporary extracted text directory
EXTRACTED_DIR = EXTRACTED_TMP_DIR

# ---------------------------------------------------------------------------
# Page-level extraction strategy
# ---------------------------------------------------------------------------
# Each page is classified exactly once, then extracted exactly one way -
# there is no block-level logic and no merging of PyMuPDF text with
# PaddleOCR text on the same page:
#
#   Digital page (no large image)  -> PyMuPDF text extraction only
#   Scanned / mixed page           -> PaddleOCR on the whole page only
#
# "Scanned / mixed" is decided by a single page-area ratio: if the images
# placed on a page cover at least IMAGE_PAGE_AREA_THRESHOLD of the page,
# the page is treated as scanned and PyMuPDF is skipped for it entirely -
# even if the page also has a digital text layer. A page with a small
# logo/letterhead/signature image stays on the PyMuPDF path, since that
# image won't come close to the threshold.

IMAGE_PAGE_AREA_THRESHOLD = 0.4


def _page_has_scanned_content(page: fitz.Page) -> bool:
    """
    Returns True if the images placed on this page cover at least
    IMAGE_PAGE_AREA_THRESHOLD of the page area.

    Uses get_image_info(), which reports each image's actual placed bbox
    on the page (unlike get_images(), which lists resources regardless of
    whether/where they're rendered). Overlapping images can cause the
    summed area to slightly exceed the true covered area - harmless here,
    since it only ever pushes a page further past the threshold, never
    under it.
    """
    page_area = page.rect.width * page.rect.height
    if page_area <= 0:
        return False

    image_area = 0.0
    for image_info in page.get_image_info():
        bbox = image_info.get("bbox")
        if not bbox:
            continue

        left, top, right, bottom = bbox
        image_area += max(0.0, right - left) * max(0.0, bottom - top)

    coverage = image_area / page_area
    logger.debug("Page image coverage: %.2f", coverage)

    return coverage >= IMAGE_PAGE_AREA_THRESHOLD


def _extract_digital_text(page: fitz.Page) -> str:
    """Plain digital text extraction for a page with no scanned content."""
    return page.get_text("text").strip()


def extract_text_from_pdf(
    pdf_path: Path,
    filename_prefix: str,
    extracted_dir: Path = EXTRACTED_DIR,
    progress_callback=None,
) -> Tuple[str, int, str, int, int, float]:
    """
    Extract text from a PDF using a simple page-level strategy: each page
    is classified once as digital or scanned, then extracted exactly one
    way (see module docstring above).

    Returns:
        Tuple[relative_text_file_path, page_count, extraction_status]
        Statuses: 'TEXT_EXTRACTED', 'FAILED'
    """
    extracted_dir.mkdir(parents=True, exist_ok=True)

    txt_filename = f"{filename_prefix}.txt"
    destination_txt_path = extracted_dir / txt_filename
    relative_txt_path = str(destination_txt_path)
    try:
        doc = fitz.open(pdf_path)
        page_count = len(doc)

        full_document = []

        digital_page_count = 0
        ocr_page_count = 0

        extraction_start = time.perf_counter()

        for page_number in range(page_count):

            page_start = time.perf_counter()

            page = doc.load_page(page_number)

            if _page_has_scanned_content(page):

                page_text = ocr_page(page)
                ocr_page_count += 1

                print(
                    f"Page {page_number + 1}/{page_count} [OCR] "
                    f"{time.perf_counter() - page_start:.2f}s"
                )

            else:

                page_text = _extract_digital_text(page)
                digital_page_count += 1

                print(
                    f"Page {page_number + 1}/{page_count} [DIGITAL] "
                    f"{time.perf_counter() - page_start:.2f}s"
                )

            if page_text.strip():
                full_document.append(page_text.strip())
            else:
                logger.debug(
                    "No extractable text found on page %d.",
                    page_number + 1,
                )
            
            if progress_callback:
                progress = int(((page_number + 1) / page_count) * 100)
                progress_callback(progress)
            

        doc.close()

        raw_text = "\n\n".join(full_document).strip()
        clean_text = raw_text.replace("\x00", "")
        extraction_time = time.perf_counter() - extraction_start

        print("=" * 80)
        print("📊 Extraction Summary")
        print("=" * 80)
        print(f"Pages         : {page_count}")
        print(f"Digital pages : {digital_page_count}")
        print(f"OCR pages     : {ocr_page_count}")
        print(f"Characters    : {len(clean_text):,}")
        print(f"Time          : {extraction_time:.2f} sec")
        print("=" * 80)

        if clean_text and len(clean_text) >= 10:
            with open(destination_txt_path, "w", encoding="utf-8") as f:
                f.write(clean_text)

            logger.info(
                "Extraction completed. pages=%d ocr_pages=%d characters=%d",
                page_count,
                ocr_page_count,
                len(clean_text),
            )

            return (
            relative_txt_path,
            page_count,
            "TEXT_EXTRACTED",
            digital_page_count,
            ocr_page_count,
            extraction_time,
        )

        logger.warning("No text extracted from PDF '%s'.", pdf_path)
        with open(destination_txt_path, "w", encoding="utf-8") as f:
            f.write("")

        return (
            relative_txt_path,
            page_count,
            "FAILED",
            0,
            0,
            0.0,
        )

    except Exception as e:
        logger.exception("Extraction failed for '%s': %s", pdf_path, e)
        with open(destination_txt_path, "w", encoding="utf-8") as f:
            f.write("")

        return (
            relative_txt_path,
            0,
            "FAILED",
            0,
            0,
            0.0,
        )


def extract_text_from_image(
    image_path: Path,
    filename_prefix: str,
    extracted_dir: Path = EXTRACTED_DIR,
    progress_callback=None,
) -> Tuple[str, int, str, int, int, float]:
    """
    Extract text from an image file using PaddleOCR directly.
    """
    extracted_dir.mkdir(parents=True, exist_ok=True)
    txt_filename = f"{filename_prefix}.txt"
    destination_txt_path = extracted_dir / txt_filename
    relative_txt_path = str(destination_txt_path)
    
    extraction_start = time.perf_counter()
    
    try:
        if progress_callback:
            progress_callback(50)
            
        clean_text = ocr_image_file(image_path)
        
        extraction_time = time.perf_counter() - extraction_start
        
        if clean_text and len(clean_text) >= 5:
            with open(destination_txt_path, "w", encoding="utf-8") as f:
                f.write(clean_text)
            return (relative_txt_path, 1, "TEXT_EXTRACTED", 0, 1, extraction_time)
            
        logger.warning("No text extracted from image '%s'.", image_path)
        with open(destination_txt_path, "w", encoding="utf-8") as f:
            f.write("")
        return (relative_txt_path, 1, "FAILED", 0, 0, extraction_time)
        
    except Exception as e:
        logger.exception("Extraction failed for image '%s': %s", image_path, e)
        with open(destination_txt_path, "w", encoding="utf-8") as f:
            f.write("")
        return (relative_txt_path, 0, "FAILED", 0, 0, 0.0)