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
import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.services.pdf_extractor import extract_text_from_pdf
from app.services.chunk_service import chunk_document
from app.services.embedding_service import generate_embeddings
from app.services.vector_store_service import delete_document_chunks, store_document_chunks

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

# Persistent record of what has already been ingested, so re-running
# ingest_all_labour_laws() can skip unchanged PDFs instead of re-running
# extraction/OCR/chunking/embedding on every file, every time. A plain
# JSON file, same lightweight-flat-file convention as
# LABOUR_LAW_SOURCE_DIR / LABOUR_LAW_EXTRACTED_DIR above. Keyed by each
# PDF's path RELATIVE to LABOUR_LAW_SOURCE_DIR (e.g. "wages/act.pdf"),
# not by bare filename, since two different PDFs could share a filename
# across different subfolders (rglob("*.pdf") is recursive). See
# _load_registry() / _save_registry() / _ingest_or_skip_single() below.
LABOUR_LAW_REGISTRY_PATH = Path("labour_law_registry.json")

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


def _compute_file_sha256(pdf_path: Path, chunk_size: int = 8192) -> str:
    """
    Compute the SHA-256 hex digest of a PDF's file CONTENTS (not its
    filename or path), used to detect whether a source PDF's actual
    content has changed between ingestion runs - e.g. the same-named
    file being replaced with a revised/amended version.

    Reads the file in fixed-size chunks rather than loading it entirely
    into memory, so this is safe for arbitrarily large source PDFs.

    Args:
        pdf_path: Path to the PDF file.
        chunk_size: Bytes read per iteration. Defaults to 8192.

    Returns:
        Hex-encoded SHA-256 digest of the file's bytes.
    """
    digest = hashlib.sha256()
    with open(pdf_path, "rb") as f:
        for block in iter(lambda: f.read(chunk_size), b""):
            digest.update(block)
    return digest.hexdigest()


def _load_registry() -> Dict[str, Dict[str, Any]]:
    """
    Load the persistent labour-law ingestion registry from
    LABOUR_LAW_REGISTRY_PATH.

    Returns:
        The registry dict, keyed by each PDF's path relative to
        LABOUR_LAW_SOURCE_DIR (see LABOUR_LAW_REGISTRY_PATH docstring),
        mapping to its last-ingested record. Returns an empty dict ONLY
        if the registry file doesn't exist yet (first-ever run) - this
        is the sole legitimate "nothing ingested yet" case.

    Raises:
        RuntimeError: If the registry file exists but cannot be read or
            parsed (corrupted/invalid JSON, permissions error, etc.).
            Deliberately NOT swallowed into an empty dict: doing so
            would make every already-ingested PDF look unrecognized,
            causing the whole labour-law source set to be silently
            reprocessed (and, in the update path, existing good chunks
            deleted) on top of a corrupted registry - exactly the kind
            of silent data-loss this registry exists to prevent. The
            original exception is chained for debugging.
    """
    if not LABOUR_LAW_REGISTRY_PATH.exists():
        return {}

    try:
        with open(LABOUR_LAW_REGISTRY_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.exception(
            "Labour-law registry at '%s' exists but could not be read or "
            "parsed. Refusing to proceed as if it were empty.",
            LABOUR_LAW_REGISTRY_PATH,
        )
        raise RuntimeError(
            f"Labour-law registry at '{LABOUR_LAW_REGISTRY_PATH}' is "
            "unreadable or corrupted. Ingestion has been stopped rather "
            "than risk treating already-ingested PDFs as new. Inspect "
            "or restore the registry file before re-running."
        ) from e


def _save_registry(registry: Dict[str, Dict[str, Any]]) -> None:
    """
    Persist the labour-law ingestion registry to LABOUR_LAW_REGISTRY_PATH
    as JSON.

    Writes to a temporary file and atomically renames it into place
    (Path.replace()), so a crash mid-write can't leave a corrupted or
    half-written registry file behind - the previous good registry
    stays intact until the new one is fully written.

    Args:
        registry: The full registry dict to persist (this REPLACES the
            file's contents - callers must pass the complete registry,
            not just the entries that changed).

    Raises:
        OSError: If the registry file cannot be written.
    """
    LABOUR_LAW_REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = LABOUR_LAW_REGISTRY_PATH.with_suffix(
        LABOUR_LAW_REGISTRY_PATH.suffix + ".tmp"
    )

    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(registry, f, indent=2, sort_keys=True)
        tmp_path.replace(LABOUR_LAW_REGISTRY_PATH)
    except Exception:
        logger.exception(
            "Failed to write labour-law registry to '%s'.",
            LABOUR_LAW_REGISTRY_PATH,
        )
        raise


def _extract_chunk_embed(pdf_path: Path) -> Dict[str, Any]:
    """
    Run extraction, chunking, and embedding for a single PDF - everything
    ingest_single_labour_law() used to do inline, up to (but NOT
    including) the ChromaDB store step.

    Factored out so the changed-PDF update path in
    _ingest_or_skip_single() can run this FIRST (before touching
    ChromaDB at all) and only delete/replace the old chunks once this
    has fully succeeded - see the "safe update ordering" note on
    _ingest_or_skip_single(). ingest_single_labour_law() itself still
    calls this and then stores, so its own behavior is unchanged.

    Args:
        pdf_path: Path to the labour-law source PDF.

    Returns:
        {
            "chunks": List[str],
            "embeddings": List[List[float]],
            "page_count": int,
            "extraction_status": str,
        }
        "chunks" and "embeddings" are empty lists if extraction did not
        yield usable text (extraction_status != "TEXT_EXTRACTED") or the
        extracted text produced no chunks.
    """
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

            # chunk_document cleans internally via text_cleaner.clean_text,
            # so raw text is passed straight through, same as before.
            chunks = chunk_document(raw_text)
            embeddings = generate_embeddings(chunks)

    return {
        "chunks": chunks,
        "embeddings": embeddings,
        "page_count": page_count,
        "extraction_status": extraction_status,
    }


def ingest_single_labour_law(pdf_path: Path) -> Dict[str, Any]:
    """
    Ingest a single bundled labour-law PDF through the existing
    extraction/chunking/embedding/vector-store pipeline and store its
    chunks in the "labour_laws" ChromaDB collection.

    This ALWAYS runs the full pipeline unconditionally - it has no
    awareness of the registry or whether the PDF has changed. It is
    used directly for brand-new sources (see _ingest_or_skip_single()),
    and remains available standalone for a manual/forced re-ingest of a
    single file.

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

    extraction_result = _extract_chunk_embed(pdf_path)
    chunks = extraction_result["chunks"]
    embeddings = extraction_result["embeddings"]
    page_count = extraction_result["page_count"]
    extraction_status = extraction_result["extraction_status"]

    if chunks:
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


def _ingest_or_skip_single(
    pdf_path: Path,
    registry: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Decide NEW / SKIPPED / UPDATED / FAILED for a single PDF against the
    registry, and act accordingly. Mutates `registry` in place and
    persists it (via _save_registry()) immediately after any successful
    NEW or UPDATE, so a later file's crash can't lose earlier progress.

    Decision:
        - No registry entry for this PDF's relative path -> NEW:
          delegates straight to ingest_single_labour_law() (no old
          chunks exist, nothing to delete).
        - Entry exists, SHA-256 of current file contents matches the
          recorded one -> SKIPPED: no extraction/OCR/chunking/embedding
          runs at all; the summary is built from the registry entry.
        - Entry exists, SHA-256 differs -> UPDATED, using this "safe
          update ordering":
            1. Run extraction/chunk/embed for the NEW content FIRST -
               nothing in ChromaDB or the registry is touched yet.
            2. Only if that succeeds and yields usable chunks: delete
               ALL of the old chunks for this document_id (this is
               what prevents stale trailing chunks when the new
               version has fewer chunks than the old one - upsert
               alone would leave e.g. chunks 101-124 behind if the new
               version only has 100).
            3. Only if the delete succeeds: store the new chunks.
            4. Only if the store succeeds: update the registry entry.
          If any step fails, the file's result is FAILED and the
          registry entry is left exactly as it was, so the next run
          will retry the update (the SHA-256 still won't match).

    Args:
        pdf_path: Path to the PDF being processed.
        registry: The full in-memory registry (mutated in place).

    Returns:
        A summary dict in the same shape as ingest_single_labour_law(),
        plus a "status" key: "NEW" | "SKIPPED" | "UPDATED" | "FAILED",
        and an "error" key (only present when status is "FAILED").
    """
    relative_key = pdf_path.relative_to(LABOUR_LAW_SOURCE_DIR).as_posix()
    sha256 = _compute_file_sha256(pdf_path)
    document_id = _generate_document_id(pdf_path)
    metadata = _infer_metadata(pdf_path)

    existing_entry = registry.get(relative_key)

    # --- Unchanged: SKIP, no pipeline work at all --------------------
    if existing_entry is not None and existing_entry.get("sha256") == sha256:
        logger.info(
            "Skipping unchanged labour-law PDF '%s' (document_id=%d).",
            relative_key, document_id,
        )
        return {
            "filename": pdf_path.name,
            "document_id": existing_entry.get("document_id", document_id),
            "extraction_status": existing_entry.get("extraction_status"),
            "page_count": existing_entry.get("page_count"),
            "chunk_count": existing_entry.get("chunk_count", 0),
            "metadata": metadata,
            "status": "SKIPPED",
        }

    is_update = existing_entry is not None

    # --- Brand-new source: no old chunks to worry about ---------------
    if not is_update:
        logger.info(
            "Ingesting new labour-law PDF '%s' (document_id=%d)...",
            relative_key, document_id,
        )
        try:
            summary = ingest_single_labour_law(pdf_path)
        except Exception as e:
            logger.exception(
                "Failed to ingest new labour-law PDF '%s'.", relative_key
            )
            return {
                "filename": pdf_path.name,
                "document_id": document_id,
                "extraction_status": "FAILED",
                "page_count": 0,
                "chunk_count": 0,
                "metadata": metadata,
                "status": "FAILED",
                "error": str(e),
            }

        if summary["extraction_status"] != "TEXT_EXTRACTED" or summary["chunk_count"] == 0:
            # Nothing usable was extracted - don't record a registry
            # entry, so this file is retried as NEW again next run.
            return {
                **summary,
                "status": "FAILED",
                "error": f"extraction_status={summary['extraction_status']}",
            }

        registry[relative_key] = {
            "filename": pdf_path.name,
            "document_id": summary["document_id"],
            "sha256": sha256,
            "ingested_at": datetime.now(timezone.utc).isoformat(),
            "chunk_count": summary["chunk_count"],
            "page_count": summary["page_count"],
            "extraction_status": summary["extraction_status"],
        }
        _save_registry(registry)

        return {**summary, "status": "NEW"}

    # --- Changed content: safe update ordering ------------------------
    logger.info(
        "Updating changed labour-law PDF '%s' (document_id=%d)...",
        relative_key, document_id,
    )

    try:
        extraction_result = _extract_chunk_embed(pdf_path)
    except Exception as e:
        logger.exception(
            "Failed to extract/chunk/embed updated labour-law PDF '%s'.",
            relative_key,
        )
        return {
            "filename": pdf_path.name,
            "document_id": existing_entry.get("document_id", document_id),
            "extraction_status": "FAILED",
            "page_count": 0,
            "chunk_count": 0,
            "metadata": metadata,
            "status": "FAILED",
            "error": str(e),
        }

    if extraction_result["extraction_status"] != "TEXT_EXTRACTED" or not extraction_result["chunks"]:
        logger.warning(
            "Update for '%s' produced no usable text (extraction_status=%s); "
            "leaving existing chunks and registry entry untouched.",
            relative_key, extraction_result["extraction_status"],
        )
        return {
            "filename": pdf_path.name,
            "document_id": existing_entry.get("document_id", document_id),
            "extraction_status": extraction_result["extraction_status"],
            "page_count": extraction_result["page_count"],
            "chunk_count": 0,
            "metadata": metadata,
            "status": "FAILED",
            "error": f"extraction_status={extraction_result['extraction_status']}",
        }

    old_document_id = existing_entry.get("document_id", document_id)

    try:
        delete_document_chunks(
            document_id=old_document_id,
            collection_name=LABOUR_LAW_COLLECTION_NAME,
        )
    except Exception as e:
        logger.exception(
            "Failed to delete old chunks for '%s' (document_id=%d) during "
            "update; existing chunks and registry entry left untouched.",
            relative_key, old_document_id,
        )
        return {
            "filename": pdf_path.name,
            "document_id": old_document_id,
            "extraction_status": extraction_result["extraction_status"],
            "page_count": extraction_result["page_count"],
            "chunk_count": 0,
            "metadata": metadata,
            "status": "FAILED",
            "error": f"Failed to delete old chunks before update: {e}",
        }

    try:
        store_document_chunks(
            document_id=document_id,
            filename=pdf_path.name,
            user_id=SYSTEM_USER_ID,
            chunks=extraction_result["chunks"],
            embeddings=extraction_result["embeddings"],
            collection_name=LABOUR_LAW_COLLECTION_NAME,
            metadata={
                "act_name": metadata["act_name"],
                "category": metadata["category"],
                "year": metadata["year"],
                "source_pdf": metadata["source_pdf"],
            },
        )
    except Exception as e:
        # Old chunks are already gone at this point and the new ones
        # failed to store - this document has NO chunks in labour_laws
        # until the next successful run. Deliberate: leaving stale old
        # chunks in place is worse for legal-data correctness than a
        # temporary gap. The registry is NOT updated, so the next run
        # will retry this file as an update again.
        logger.exception(
            "Old chunks for '%s' (document_id=%d) were removed but the "
            "new chunks failed to store; this document has no chunks in "
            "labour_laws until the next successful run.",
            relative_key, document_id,
        )
        return {
            "filename": pdf_path.name,
            "document_id": document_id,
            "extraction_status": extraction_result["extraction_status"],
            "page_count": extraction_result["page_count"],
            "chunk_count": 0,
            "metadata": metadata,
            "status": "FAILED",
            "error": f"Old chunks were removed but new chunks failed to store: {e}",
        }

    registry[relative_key] = {
        "filename": pdf_path.name,
        "document_id": document_id,
        "sha256": sha256,
        "ingested_at": datetime.now(timezone.utc).isoformat(),
        "chunk_count": len(extraction_result["chunks"]),
        "page_count": extraction_result["page_count"],
        "extraction_status": extraction_result["extraction_status"],
    }
    _save_registry(registry)

    return {
        "filename": pdf_path.name,
        "document_id": document_id,
        "extraction_status": extraction_result["extraction_status"],
        "page_count": extraction_result["page_count"],
        "chunk_count": len(extraction_result["chunks"]),
        "metadata": metadata,
        "status": "UPDATED",
    }


def ingest_all_labour_laws() -> List[Dict[str, Any]]:
    """
    Process every PDF found under LABOUR_LAW_SOURCE_DIR (recursively, so
    PDFs organised into subfolders such as wages/, maternity/,
    gratuity/ are all discovered), skipping any whose content hasn't
    changed since the last run.

    Loads the persistent registry once, then for each PDF (in sorted
    path order) delegates the NEW/SKIP/UPDATE decision to
    _ingest_or_skip_single(), which also persists any registry change
    immediately. A single PDF raising an unexpected exception is caught
    here and reported as FAILED for that file only - it does not abort
    the rest of the batch.

    Returns:
        A list of per-file summary dicts, one per PDF found, in the
        same shape returned by ingest_single_labour_law() plus a
        "status" key ("NEW" | "SKIPPED" | "UPDATED" | "FAILED") and,
        for FAILED entries, an "error" key. Returns an empty list if
        LABOUR_LAW_SOURCE_DIR does not exist or contains no PDFs.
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

    logger.info("Processing %d labour-law PDF(s)...", len(pdf_paths))

    registry = _load_registry()
    results: List[Dict[str, Any]] = []

    for pdf_path in pdf_paths:
        try:
            result = _ingest_or_skip_single(pdf_path, registry)
        except Exception as e:
            logger.exception("Unexpected failure processing '%s'.", pdf_path.name)
            result = {
                "filename": pdf_path.name,
                "document_id": _generate_document_id(pdf_path),
                "extraction_status": "FAILED",
                "page_count": 0,
                "chunk_count": 0,
                "metadata": _infer_metadata(pdf_path),
                "status": "FAILED",
                "error": str(e),
            }
        results.append(result)

    logger.info("Finished processing %d labour-law PDF(s).", len(results))

    return results


def delete_labour_law(document_id: int) -> Dict[str, Any]:
    """
    Developer-only: remove a labour-law source from retrieval entirely.

    The registry is updated BEFORE ChromaDB deletion. This ordering prevents
    a successful ChromaDB deletion followed by a registry-write failure from
    leaving the registry claiming that the document is still ingested.

    Deletes every ChromaDB chunk for `document_id` from the
    "labour_laws" collection ONLY (via
    vector_store_service.delete_document_chunks(), scoped explicitly to
    LABOUR_LAW_COLLECTION_NAME - this never touches
    "employment_contracts") and removes the matching registry entry, if
    any.

    Does NOT delete the physical source PDF under LABOUR_LAW_SOURCE_DIR
    - the source file remains entirely under developer control. If the
    PDF is still on disk, the next ingest_all_labour_laws() run will see
    no registry entry for it and re-ingest it as a NEW source - this is
    expected and intentional, not a bug to guard against.

    There is no user-facing API route for this - it is a developer-only
    Python function (call it directly, e.g. from a REPL or a small
    one-off script).

    Args:
        document_id: The labour-law document_id to remove.

    Returns:
        {
            "document_id": int,
            "deleted_chunk_count": int,
            "registry_entry_removed": bool,
            "registry_key": Optional[str],
        }

    Raises:
        Exception: If registry persistence fails before ChromaDB deletion,
            ChromaDB is left untouched. If ChromaDB deletion fails after
            registry removal, the registry remains removed so the next
            ingestion run treats the source as NEW rather than SKIPPED.
    """
    registry = _load_registry()
    removed_key: Optional[str] = None

    # Remove and persist the registry entry FIRST. If persistence fails,
    # ChromaDB is deliberately left untouched so the registry cannot claim
    # a deletion that never completed.
    for key, entry in list(registry.items()):
        if entry.get("document_id") == document_id:
            removed_key = key
            del registry[key]
            break

    if removed_key is not None:
        _save_registry(registry)

    # Delete retrieval data only after the registry update succeeds.
    # If this fails, the registry remains removed, so the next ingestion
    # run will classify the source as NEW and retry it rather than SKIP it.
    delete_result = delete_document_chunks(
        document_id=document_id,
        collection_name=LABOUR_LAW_COLLECTION_NAME,
    )

    logger.info(
        "Deleted labour-law document_id=%d: %d chunk(s) removed, registry "
        "entry %s.",
        document_id, delete_result["deleted_count"],
        f"'{removed_key}' removed" if removed_key else "not found",
    )

    return {
        "document_id": document_id,
        "deleted_chunk_count": delete_result["deleted_count"],
        "registry_entry_removed": removed_key is not None,
        "registry_key": removed_key,
    }
