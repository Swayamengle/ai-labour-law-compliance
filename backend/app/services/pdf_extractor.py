import logging
from pathlib import Path
from typing import Tuple

import fitz  # PyMuPDF

logger = logging.getLogger(__name__)

# Project-relative extracted text directory (backend/extracted/)
EXTRACTED_DIR = Path("extracted")


def extract_text_from_pdf(pdf_path: Path, filename_prefix: str) -> Tuple[str, int, str]:
    """
    Extracts raw text from a PDF file using PyMuPDF (fitz).
    Saves extracted text to backend/extracted/<filename_prefix>.txt as UTF-8.
    
    Returns:
        Tuple[text_file_path_str, page_count, extraction_status]
        Statuses: 'TEXT_EXTRACTED', 'NEEDS_OCR', 'FAILED'
    """
    # Ensure extracted directory exists
    EXTRACTED_DIR.mkdir(parents=True, exist_ok=True)

    txt_filename = f"{filename_prefix}.txt"
    destination_txt_path = EXTRACTED_DIR / txt_filename
    relative_txt_path = str(Path("extracted") / txt_filename)

    try:
        doc = fitz.open(pdf_path)
        page_count = len(doc)

        full_text_list = []
        for page in doc:
            page_text = page.get_text("text")
            if page_text:
                full_text_list.append(page_text)

        doc.close()

        raw_text = "\n\n".join(full_text_list).strip()
        # Clean null bytes to ensure safe text processing
        clean_text = raw_text.replace("\x00", "")

        # Check if text was extracted or if the document is scanned / image-only
        if not clean_text or len(clean_text.strip()) < 10:
            status = "NEEDS_OCR"
            with open(destination_txt_path, "w", encoding="utf-8") as f:
                f.write("")
        else:
            status = "TEXT_EXTRACTED"
            with open(destination_txt_path, "w", encoding="utf-8") as f:
                f.write(clean_text)

        return relative_txt_path, page_count, status

    except Exception as e:
        logger.error(f"Failed to extract text from PDF {pdf_path}: {e}")
        # In case of parsing failure, write an empty file and record FAILED status
        with open(destination_txt_path, "w", encoding="utf-8") as f:
            f.write("")
        return relative_txt_path, 0, "FAILED"
