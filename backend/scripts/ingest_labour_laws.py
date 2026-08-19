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
            "No labour-law PDFs found "
            "(source directory missing or empty)."
        )
        return

    new_results = [r for r in results if r.get("status") == "NEW"]
    skipped_results = [r for r in results if r.get("status") == "SKIPPED"]
    updated_results = [r for r in results if r.get("status") == "UPDATED"]
    failed_results = [r for r in results if r.get("status") == "FAILED"]

    print("\nLabour Law Ingestion")
    print("-" * 40)
    print(f"\nFound: {len(results)} PDF(s)\n")

    for r in skipped_results:
        print(f"SKIPPED:")
        print(f"  {r['filename']}")
        print(f"  Already ingested (unchanged)\n")

    for r in new_results:
        print(f"NEW:")
        print(f"  {r['filename']}")
        print(f"  Extracted: {r.get('page_count', 0)} page(s)")
        print(f"  Chunks: {r.get('chunk_count', 0)}")
        print(f"  Stored: labour_laws\n")

    for r in updated_results:
        print(f"UPDATED:")
        print(f"  {r['filename']}")
        print(f"  Source content changed")
        print(f"  Old chunks removed")
        print(f"  New chunks stored: {r.get('chunk_count', 0)}\n")

    for r in failed_results:
        print(f"FAILED:")
        print(f"  {r['filename']}")
        print(f"  {r.get('error', 'unknown error')}\n")

    print("-" * 40)
    print(f"Found:   {len(results)}")
    print(f"New:     {len(new_results)}")
    print(f"Skipped: {len(skipped_results)}")
    print(f"Updated: {len(updated_results)}")
    print(f"Failed:  {len(failed_results)}")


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

    if any(r.get("status") == "FAILED" for r in results):
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())