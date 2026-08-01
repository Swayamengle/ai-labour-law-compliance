# AI Labour Law Compliance

Major Project

Status: Requirement Analysis

## OCR Setup

This project uses Tesseract OCR for scanned PDFs.

1. Install Tesseract OCR:
   https://github.com/UB-Mannheim/tesseract/wiki

2. On Windows, if needed, set the path in `ocr_service.py` or configure the `TESSERACT_CMD` environment variable.

3. Install Python dependencies:

```bash
pip install -r requirements.txt