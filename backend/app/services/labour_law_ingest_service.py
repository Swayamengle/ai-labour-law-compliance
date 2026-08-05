"""
labour_law_ingest_service.py

Thin ingestion driver for bundled labour-law PDFs (developer-managed,
shipped with the application - NOT user uploads).

This module's only responsibility is to walk each labour-law PDF through
the exact same pipeline already used for employment-contract uploads:

    extract_text_from_pdf()  (app.services.pdf_extractor)
        -> perform_ocr_on_pdf()  (app.services.ocr_service, fallback only)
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

import logging
from pathlib import Path
from typing import Any, Dict, List

from app.services.pdf_extractor import extract_text_from_pdf
from app.services.ocr_service import perform_ocr_on_pdf
from app.services.chunk_service import chunk_document
from app.services.embedding_service import generate_embeddings
from app.services.vector_store_service import store_document_chunks

logger = logging.getLogger(__name__)

# Directory where bundled labour-law source PDFs live. Developer-managed,
# shipped with the application - mirrors the UPLOAD_DIR / EXTRACTED_DIR
# conventions used elsewhere in this project, but is not written to by
# end users.
LABOUR_LAW_SOURCE_DIR = Path("labour_law_sources")

# Name of the ChromaDB collection labour-law chunks are stored in. Kept
# local to this module - vector_store_service.py itself remains agnostic
# of any specific collection name beyond its "employment_contracts"
# default.
LABOUR_LAW_COLLECTION_NAME = "labour_laws"

# ---------------------------------------------------------------------------
# Deterministic ID registry
# ---------------------------------------------------------------------------
# store_document_chunks() requires an integer `document_id` to build
# per-chunk ids ("doc{document_id}_chunk{n}") and metadata. Labour-law
# PDFs have no Postgres Document row to source an id from, so we use a
# small, explicit, hand-maintained registry instead of a synthetic/hash
# derived id. This keeps ids:
#   - stable across runs (safe for upsert-based re-ingestion)
#   - human-readable / debuggable (e.g. "doc9001_chunk3" is obviously a
#     labour-law chunk, not a contract chunk, and maps back to a known
#     source file below)
#   - guaranteed not to collide with Postgres-assigned contract document
#     ids, by using a distinct numeric range (9000+)
#
# To add a new bundled labour-law PDF: add its filename (as it appears in
# LABOUR_LAW_SOURCE_DIR) and the next unused id to this mapping.
LABOUR_LAW_DOCUMENT_ID_REGISTRY: Dict[str, int] = {
    # Example:
    # "code_on_wages_2019.pdf": 9001,
    # "industrial_relations_code_2020.pdf": 9002,
}

# Sentinel user_id stored in chunk metadata for labour-law chunks, since
# these documents have no owning end user. Distinct from any real
# Postgres user id (which start at 1).
LABOUR_LAW_USER_ID = 0


def _get_registered_document_id(pdf_path: Path) -> int:
    """
    Look up the stable, human-readable document_id for a bundled
    labour-law PDF from LABOUR_LAW_DOCUMENT_ID_REGISTRY.

    Args:
        pdf_path: Path to the labour-law source PDF.

    Returns:
        The registered integer document_id for this filename.

    Raises:
        KeyError: If `pdf_path.name` has no entry in
            LABOUR_LAW_DOCUMENT_ID_REGISTRY. This is deliberate - new
            bundled PDFs must be explicitly registered rather than
            silently assigned an id.
    """
    filename = pdf_path.name

    if filename not in LABOUR_LAW_DOCUMENT_ID_REGISTRY:
        raise KeyError(
            f"'{filename}' has no entry in LABOUR_LAW_DOCUMENT_ID_REGISTRY. "
            "Add a stable document_id for this file before ingesting it."
        )

    return LABOUR_LAW_DOCUMENT_ID_REGISTRY[filename]


def ingest_single_labour_law(pdf_path: Path) -> Dict[str, Any]:
    """
    Ingest a single bundled labour-law PDF through the existing
    extraction/OCR/chunking/embedding/vector-store pipeline and store its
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
            }
        chunk_count is 0 if extraction/OCR did not yield usable text, or
        if no chunks were produced.

    Raises:
        KeyError: If the PDF's filename is not registered in
            LABOUR_LAW_DOCUMENT_ID_REGISTRY.
        RuntimeError: If chunk/embedding storage fails downstream.
    """
    filename = pdf_path.name
    document_id = _get_registered_document_id(pdf_path)

    logger.info(
        "Ingesting labour-law PDF '%s' (document_id=%d)...", filename, document_id
    )

    # Step 1: digital text extraction (PyMuPDF, with inline per-block OCR
    # fallback), reused exactly as employment-contract uploads use it.
    text_file_path, page_count, extraction_status = extract_text_from_pdf(
        pdf_path=pdf_path,
        filename_prefix=f"labourlaw_{pdf_path.stem}",
    )

    # Step 2: full-page OCR fallback for scanned/image-only PDFs, same
    # conditional used in document_service.save_upload_file.
    if extraction_status == "NEEDS_OCR":
        text_file_path, ocr_pages, extraction_status, _confidence_data = (
            perform_ocr_on_pdf(
                pdf_path=pdf_path,
                filename_prefix=f"labourlaw_{pdf_path.stem}",
            )
        )
        if ocr_pages > 0:
            page_count = ocr_pages

    chunks: List[str] = []
    embeddings: List[List[float]] = []

    if extraction_status == "TEXT_EXTRACTED" and text_file_path:
        extracted_file = Path(text_file_path)

        if extracted_file.exists():
            with open(extracted_file, "r", encoding="utf-8") as f:
                raw_text = f.read()

            # Step 3: chunking (chunk_document cleans internally via
            # text_cleaner.clean_text, so raw text is passed straight
            # through, same as the contract-upload path).
            chunks = chunk_document(raw_text)

            # Step 4: embedding.
            embeddings = generate_embeddings(chunks)

            # Step 5: vector-store persistence, targeting the
            # "labour_laws" collection instead of the default
            # "employment_contracts" collection.
            store_document_chunks(
                document_id=document_id,
                filename=filename,
                user_id=LABOUR_LAW_USER_ID,
                chunks=chunks,
                embeddings=embeddings,
                collection_name=LABOUR_LAW_COLLECTION_NAME,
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
    }

    logger.info("Ingested labour-law PDF '%s': %s", filename, summary)

    return summary


def ingest_all_labour_laws() -> List[Dict[str, Any]]:
    """
    Ingest every PDF found in LABOUR_LAW_SOURCE_DIR by calling
    ingest_single_labour_law() on each, in sorted filename order.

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

    pdf_paths = sorted(LABOUR_LAW_SOURCE_DIR.glob("*.pdf"))

    if not pdf_paths:
        logger.warning(
            "No PDFs found in LABOUR_LAW_SOURCE_DIR '%s'.", LABOUR_LAW_SOURCE_DIR
        )
        return []

    logger.info("Ingesting %d labour-law PDF(s)...", len(pdf_paths))

    results = [ingest_single_labour_law(pdf_path) for pdf_path in pdf_paths]

    logger.info("Finished ingesting %d labour-law PDF(s).", len(results))

    return results