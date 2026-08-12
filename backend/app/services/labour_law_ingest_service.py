"""
labour_law_ingest_service.py

Thin ingestion driver for bundled labour-law PDFs (developer-managed,
shipped with the application - NOT user uploads).

This module's only responsibility is to walk each labour-law PDF through
the exact same pipeline already used for employment-contract uploads:

    extract_text_from_pdf()  (app.services.pdf_extractor; performs its
                               own page-level digital/scanned classification
                               and OCR fallback internally)
        -> chunk_document()      (app.services.chunk_service; cleans internally)
        -> generate_embeddings() (app.services.embedding_service)
        -> store_document_chunks() (app.services.vector_store_service,
                                     targeting the "labour_laws" collection)

It intentionally does NOT:
    - handle UploadFile / multipart upload concerns
    - require user_id or authentication
    - create/touch any Document ORM row or open a DB session
    - duplicate any extraction, cleaning, chunking, embedding, or
      vector-store logic - all of it is imported and reused as-is

Employment-contract upload behavior (app.services.document_service) is
completely unaffected by this module: it is not imported by, and does
not import, document_service.py.
"""

import hashlib
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.services.pdf_extractor import extract_text_from_pdf
from app.services.chunk_service import chunk_document
from app.services.embedding_service import generate_embeddings
from app.services.vector_store_service import store_document_chunks

logger = logging.getLogger(__name__)

# Directory where bundled labour-law source PDFs live. Developer-managed,
# shipped with the application - mirrors the UPLOAD_DIR / EXTRACTED_DIR
# conventions used elsewhere in this project, but is not written to by
# end users. PDFs may be organised into subfolders (e.g. wages/,
# maternity/, gratuity/) - see ingest_all_labour_laws().
LABOUR_LAW_SOURCE_DIR = Path("indian_labour_law_sources")
LABOUR_LAW_EXTRACTED_DIR = Path("extracted/labour_laws")

# Name of the ChromaDB collection labour-law chunks are stored in. Kept
# local to this module - vector_store_service.py itself remains agnostic
# of any specific collection name beyond its "employment_contracts"
# default.
LABOUR_LAW_COLLECTION_NAME = "labour_laws"

# Sentinel user_id stored in chunk metadata for labour-law chunks, since
# these documents have no owning end user. Distinct from any real
# Postgres user id (which start at 1).
SYSTEM_USER_ID = 0

# Numeric offset used to keep deterministically-generated labour-law
# document_ids clear of any real Postgres-assigned contract document id.
# (Contract ids start at 1; this reserves a distinct high range instead
# of a hand-maintained registry.)
LABOUR_LAW_ID_OFFSET = 9_000_000
LABOUR_LAW_ID_MODULUS = 1_000_000

_YEAR_PATTERN = re.compile(r"(18|19|20)\d{2}")


def _generate_document_id(pdf_path: Path) -> int:
    """
    Deterministically derive a stable integer document_id from a
    labour-law PDF's filename, with no manual registry and no database
    lookup.

    Uses hashlib (not Python's built-in hash(), which is randomised per
    interpreter run via PYTHONHASHSEED and therefore not stable across
    runs) so the same filename always produces the same id, safe for use
    as a Chroma document/chunk id and stable across re-ingestion
    (upserts).

    Args:
        pdf_path: Path to the labour-law source PDF.

    Returns:
        A deterministic integer document_id in the
        [LABOUR_LAW_ID_OFFSET, LABOUR_LAW_ID_OFFSET + LABOUR_LAW_ID_MODULUS)
        range, derived from pdf_path.name.
    """
    digest = hashlib.sha256(pdf_path.name.encode("utf-8")).hexdigest()
    numeric = int(digest[:8], 16)
    return LABOUR_LAW_ID_OFFSET + (numeric % LABOUR_LAW_ID_MODULUS)


def _infer_metadata(pdf_path: Path) -> Dict[str, Any]:
    """
    Infer lightweight, filterable metadata for a labour-law PDF from its
    path relative to LABOUR_LAW_SOURCE_DIR, for future Hybrid RAG use
    (e.g. filtering retrieval by Act or category).

    No external lookups, no manual per-file registry - just simple,
    best-effort inference from the folder/file name:
        - category:  the immediate subfolder name under
                     LABOUR_LAW_SOURCE_DIR (e.g. "wages", "maternity"),
                     or "general" if the PDF sits directly in
                     LABOUR_LAW_SOURCE_DIR.
        - act_name:  the filename stem, underscores/hyphens turned into
                     spaces and title-cased (e.g.
                     "code_on_wages_2019.pdf" -> "Code On Wages 2019").
        - year:      the first 4-digit year (18xx/19xx/20xx) found in the
                     filename, if any, else None.
        - source_pdf: the raw filename, for traceability back to source.

    Args:
        pdf_path: Path to the labour-law source PDF.

    Returns:
        A metadata dict with keys: category, act_name, year, source_pdf.
    """
    try:
        relative_parts = pdf_path.relative_to(LABOUR_LAW_SOURCE_DIR).parts
    except ValueError:
        # pdf_path isn't under LABOUR_LAW_SOURCE_DIR (e.g. ingest_single_labour_law
        # called directly with an arbitrary path) - fall back gracefully.
        relative_parts = (pdf_path.name,)

    category = relative_parts[0] if len(relative_parts) > 1 else "general"

    act_name = pdf_path.stem.replace("_", " ").replace("-", " ").title()

    year_match = _YEAR_PATTERN.search(pdf_path.stem)
    year: Optional[int] = int(year_match.group()) if year_match else None

    return {
        "act_name": act_name,
        "category": category,
        "year": year,
        "source_pdf": pdf_path.name,
    }


def ingest_single_labour_law(pdf_path: Path) -> Dict[str, Any]:
    """
    Ingest a single bundled labour-law PDF through the existing
    extraction/chunking/embedding/vector-store pipeline and store its
    chunks in the "labour_laws" ChromaDB collection.

    Mirrors the tail of app.services.document_service.save_upload_file,
    minus all UploadFile/user/Document-ORM handling, and reuses every
    pipeline helper unchanged.

    Args:
        pdf_path: Path to the labour-law source PDF (expected to live
            under LABOUR_LAW_SOURCE_DIR, though any valid path works).

    Returns:
        A summary dict:
            {
                "filename": str,
                "document_id": int,
                "extraction_status": str,
                "page_count": int,
                "chunk_count": int,
                "metadata": dict,
            }
        chunk_count is 0 if extraction did not yield usable text, or if
        no chunks were produced.

    Raises:
        RuntimeError: If chunk/embedding storage fails downstream.
    """
    filename = pdf_path.name
    document_id = _generate_document_id(pdf_path)
    metadata = _infer_metadata(pdf_path)

    logger.info(
        "Ingesting labour-law PDF '%s' (document_id=%d, category=%s)...",
        filename, document_id, metadata["category"],
    )

    # Step 1: text extraction. extract_text_from_pdf() now classifies
    # each page (digital -> PyMuPDF, scanned -> PaddleOCR) and handles
    # OCR internally, so no separate OCR fallback pass is needed here.
    (
        text_file_path,
        page_count,
        extraction_status,
        digital_pages,
        ocr_pages,
        extraction_time,
    ) = extract_text_from_pdf(
        pdf_path=pdf_path,
        filename_prefix=f"labourlaw_{pdf_path.stem}",
        extracted_dir=LABOUR_LAW_EXTRACTED_DIR,
    )

    chunks: List[str] = []
    embeddings: List[List[float]] = []

    if extraction_status == "TEXT_EXTRACTED" and text_file_path:
        extracted_file = Path(text_file_path)

        if extracted_file.exists():
            with open(extracted_file, "r", encoding="utf-8") as f:
                raw_text = f.read()

            # Step 2: chunking (chunk_document cleans internally via
            # text_cleaner.clean_text, so raw text is passed straight
            # through, same as the contract-upload path).
            chunks = chunk_document(raw_text)

            # Step 3: embedding.
            embeddings = generate_embeddings(chunks)

            # Step 4: vector-store persistence, targeting the
            # "labour_laws" collection instead of the default
            # "employment_contracts" collection, with the inferred
            # act/category/year metadata attached for future Hybrid RAG
            # filtering.
            store_document_chunks(
                document_id=document_id,
                filename=filename,
                user_id=SYSTEM_USER_ID,
                chunks=chunks,
                embeddings=embeddings,
                collection_name=LABOUR_LAW_COLLECTION_NAME,
                metadata={
                    "act_name": metadata["act_name"],
                    "category": metadata["category"],
                    "year": metadata["year"],
                    "source_pdf": metadata["source_pdf"],
                },
            )
    else:
        logger.warning(
            "Skipping chunk/embedding/storage for '%s': extraction_status=%s",
            filename, extraction_status,
        )

    summary = {
        "filename": filename,
        "document_id": document_id,
        "extraction_status": extraction_status,
        "page_count": page_count,
        "chunk_count": len(chunks),
        "metadata": metadata,
    }

    logger.info("Ingested labour-law PDF '%s': %s", filename, summary)

    return summary


def ingest_all_labour_laws() -> List[Dict[str, Any]]:
    """
    Ingest every PDF found under LABOUR_LAW_SOURCE_DIR (recursively, so
    PDFs organised into subfolders such as wages/, maternity/,
    gratuity/ are all discovered) by calling ingest_single_labour_law()
    on each, in sorted path order.

    Returns:
        A list of per-file summary dicts, one per PDF processed, in the
        same shape returned by ingest_single_labour_law(). Returns an
        empty list if LABOUR_LAW_SOURCE_DIR does not exist or contains
        no PDFs.
    """
    if not LABOUR_LAW_SOURCE_DIR.exists():
        logger.warning(
            "LABOUR_LAW_SOURCE_DIR '%s' does not exist; nothing to ingest.",
            LABOUR_LAW_SOURCE_DIR,
        )
        return []

    pdf_paths = sorted(LABOUR_LAW_SOURCE_DIR.rglob("*.pdf"))

    if not pdf_paths:
        logger.warning(
            "No PDFs found under LABOUR_LAW_SOURCE_DIR '%s'.", LABOUR_LAW_SOURCE_DIR
        )
        return []

    logger.info("Ingesting %d labour-law PDF(s)...", len(pdf_paths))

    results = [ingest_single_labour_law(pdf_path) for pdf_path in pdf_paths]

    logger.info("Finished ingesting %d labour-law PDF(s).", len(results))

    return results