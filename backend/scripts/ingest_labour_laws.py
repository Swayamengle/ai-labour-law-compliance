"""
scripts/ingest_labour_laws.py

Developer-only local command to trigger ingestion of bundled labour-law
PDFs.

This script contains NO extraction, OCR, chunking, embedding, or
ChromaDB logic of its own. It simply calls the existing
app.services.labour_law_ingest_service.ingest_all_labour_laws()
and prints a summary of the results.

Run from the backend directory:

    python scripts/ingest_labour_laws.py
"""

import sys
from pathlib import Path

# Add the backend project root to Python's import path.
# This allows "app.services..." to work when this script is executed
# directly from the scripts/ directory.
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.services.labour_law_ingest_service import ingest_all_labour_laws


def _print_summary(results):
    if not results:
        print(
            "No labour-law PDFs were ingested "
            "(source directory missing or empty)."
        )
        return

    print(f"\nIngested {len(results)} labour-law PDF(s):\n")

    print(
        f"{'Filename':<40}"
        f"{'Document ID':<15}"
        f"{'Status':<20}"
        f"{'Pages':<8}"
        f"{'Chunks':<8}"
    )
    print("-" * 91)

    total_pages = 0
    total_chunks = 0
    failed = 0

    for result in results:
        filename = result.get("filename", "?")
        document_id = result.get("document_id", "?")
        status = result.get("extraction_status", "?")
        page_count = result.get("page_count", 0)
        chunk_count = result.get("chunk_count", 0)

        total_pages += page_count or 0
        total_chunks += chunk_count or 0

        if status != "TEXT_EXTRACTED" or chunk_count == 0:
            failed += 1

        print(
            f"{filename:<40}"
            f"{str(document_id):<15}"
            f"{status:<20}"
            f"{page_count:<8}"
            f"{chunk_count:<8}"
        )

    print("-" * 91)
    print(f"Total PDFs processed: {len(results)}")
    print(f"Total pages:          {total_pages}")
    print(f"Total chunks:         {total_chunks}")
    print(f"PDFs with issues:     {failed}")


def main() -> int:
    try:
        results = ingest_all_labour_laws()
    except Exception as exc:
        print(
            f"Labour-law ingestion failed: {exc}",
            file=sys.stderr,
        )
        return 1

    _print_summary(results)

    if not results:
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())