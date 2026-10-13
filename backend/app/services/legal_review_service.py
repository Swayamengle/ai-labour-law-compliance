"""
legal_review_service.py

Admin review and approval workflow for legal knowledge base sources.
Controls indexing into the active ChromaDB 'labour_laws' collection.

Ensures:
- Documents never enter active legal knowledge base until approved by an administrator.
- Rejection or revocation purges vectorized chunks from ChromaDB.
- Version transitions deactivate older versions and seamlessly update vector indices.
- Reuses existing chunking, embedding, and vector store services.
"""

import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional
from sqlalchemy.orm import Session

from app.models.legal_source import LegalKnowledgeSource
from app.models.user import User
from app.services.chunk_service import chunk_document
from app.services.embedding_service import generate_embeddings
from app.services.vector_store_service import delete_document_chunks, store_document_chunks
from app.services.labour_law_ingest_service import (
    LABOUR_LAW_COLLECTION_NAME,
    LABOUR_LAW_ID_MODULUS,
    LABOUR_LAW_ID_OFFSET,
    SYSTEM_USER_ID,
    _load_registry,
    _save_registry,
)

logger = logging.getLogger(__name__)


def generate_chroma_id_for_source(source: LegalKnowledgeSource) -> int:
    """Generate deterministic document_id for ChromaDB from source URL or title."""
    seed_str = f"{source.source_url}_{source.version}"
    digest = hashlib.sha256(seed_str.encode("utf-8")).hexdigest()
    numeric = int(digest[:8], 16)
    return LABOUR_LAW_ID_OFFSET + (numeric % LABOUR_LAW_ID_MODULUS)


def approve_legal_source(
    db: Session,
    source_id: int,
    admin_user: User,
) -> Dict[str, Any]:
    """
    Approve a legal document for inclusion in the active legal knowledge base.
    Decouples legal review approval from technical indexing:
    1. Records legal review approval.
    2. Chunks extracted text, generates embeddings, and stores in ChromaDB.
    3. Sets indexing_status to 'INDEXED' and is_active=True only if vector write is confirmed.
    4. If indexing fails, keeps legal approval but sets indexing_status='INDEX_FAILED' and is_active=False.
    """
    source = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.id == source_id).first()
    if not source:
        raise ValueError(f"Legal source with id {source_id} not found.")

    if not source.extracted_text_path or not Path(source.extracted_text_path).exists():
        raise ValueError(
            f"Cannot approve document '{source.document_title}': Extracted text file not found at "
            f"'{source.extracted_text_path}'. Please re-extract or check extraction status."
        )

    # 1. Read extracted text
    with open(source.extracted_text_path, "r", encoding="utf-8") as f:
        raw_text = f.read()

    if not raw_text.strip():
        raise ValueError(f"Extracted text file for '{source.document_title}' is empty.")

    # 2. Record approval immediately
    source.legal_review_status = "APPROVED"
    source.reviewed_by_id = admin_user.id
    source.reviewed_at = datetime.now(timezone.utc)
    source.error_message = None
    db.commit()
    db.refresh(source)

    # 3. Attempt vector indexing
    try:
        # Chunk document
        chunks = chunk_document(raw_text)
        if not chunks:
            raise ValueError(f"Chunking produced 0 chunks for '{source.document_title}'.")

        # Generate embeddings
        embeddings = generate_embeddings(chunks)

        # Generate deterministic Chroma doc id
        chroma_doc_id = source.chroma_doc_id or generate_chroma_id_for_source(source)

        # Handle previous version if exists - remove its chunks so they don't linger
        if source.previous_version_id:
            prev = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.id == source.previous_version_id).first()
            if prev and prev.chroma_doc_id:
                try:
                    delete_document_chunks(
                        document_id=prev.chroma_doc_id,
                        collection_name=LABOUR_LAW_COLLECTION_NAME,
                    )
                    prev.is_active = False
                    prev.indexing_status = "NOT_INDEXED"
                    logger.info(f"Deactivated previous version {prev.id} (chroma_id: {prev.chroma_doc_id})")
                except Exception as e:
                    logger.warning(f"Could not delete old chunks for prev version {prev.id}: {e}")

        # Store in ChromaDB 'labour_laws' collection with rich metadata
        store_document_chunks(
            document_id=chroma_doc_id,
            filename=source.document_title,
            user_id=SYSTEM_USER_ID,
            chunks=chunks,
            embeddings=embeddings,
            collection_name=LABOUR_LAW_COLLECTION_NAME,
            metadata={
                "legal_source_id": source.id,
                "content_hash": source.content_hash or "",
                "version": source.version,
                "act_name": source.document_title,
                "category": source.jurisdiction,
                "document_type": source.document_type,
                "jurisdiction": source.jurisdiction,
                "source_url": source.source_url or source.resolved_url or "",
                "source_name": source.source_name,
                "source_pdf": Path(source.file_path).name if source.file_path else source.document_title,
                "effective_date": source.effective_date or "",
                "publication_date": source.publication_date or "",
            },
        )

        # Update database record as successfully active & indexed
        source.indexing_status = "INDEXED"
        source.processing_status = "INDEXED"
        source.is_active = True
        source.chunk_count = len(chunks)
        source.chroma_doc_id = chroma_doc_id
        source.error_message = None

        db.commit()
        db.refresh(source)

        # Sync into labour_law_registry.json for backwards compatibility
        try:
            registry = _load_registry()
            reg_key = Path(source.file_path).name if source.file_path else source.document_title
            registry[reg_key] = {
                "filename": reg_key,
                "document_id": chroma_doc_id,
                "sha256": source.content_hash,
                "ingested_at": datetime.now(timezone.utc).isoformat(),
                "chunk_count": len(chunks),
                "page_count": source.page_count or 0,
                "extraction_status": "TEXT_EXTRACTED",
            }
            _save_registry(registry)
        except Exception as e:
            logger.warning(f"Failed to update labour_law_registry.json during approval: {e}")

        logger.info(f"Approved and indexed legal source '{source.document_title}' (id={source.id}, chroma_doc_id={chroma_doc_id})")

        return {
            "message": f"Document '{source.document_title}' approved and indexed into active knowledge base.",
            "source_id": source.id,
            "document_title": source.document_title,
            "chroma_doc_id": chroma_doc_id,
            "chunk_count": len(chunks),
            "legal_review_status": source.legal_review_status,
            "indexing_status": source.indexing_status,
            "is_active": source.is_active,
        }

    except Exception as e:
        logger.exception(f"Indexing failed for approved document '{source.document_title}': {e}")
        source.indexing_status = "INDEX_FAILED"
        source.is_active = False
        source.error_message = f"Indexing failed: {str(e)}"
        db.commit()
        db.refresh(source)
        return {
            "message": f"Document '{source.document_title}' approved, but vector indexing failed: {str(e)}",
            "source_id": source.id,
            "document_title": source.document_title,
            "chroma_doc_id": source.chroma_doc_id,
            "chunk_count": 0,
            "legal_review_status": source.legal_review_status,
            "indexing_status": source.indexing_status,
            "is_active": source.is_active,
            "error": str(e),
        }


def retry_indexing_document(
    db: Session,
    source_id: int,
    admin_user: User,
) -> Dict[str, Any]:
    """
    Retry vector indexing for an already approved legal document whose indexing failed or is pending.
    """
    source = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.id == source_id).first()
    if not source:
        raise ValueError(f"Legal source with id {source_id} not found.")

    if source.legal_review_status != "APPROVED":
        raise ValueError(f"Document '{source.document_title}' is not approved (status: {source.legal_review_status}). Only approved documents can be indexed.")

    if not source.extracted_text_path or not Path(source.extracted_text_path).exists():
        raise ValueError(f"Extracted text file missing at '{source.extracted_text_path}'.")

    with open(source.extracted_text_path, "r", encoding="utf-8") as f:
        raw_text = f.read()

    if not raw_text.strip():
        raise ValueError(f"Extracted text file for '{source.document_title}' is empty.")

    try:
        chunks = chunk_document(raw_text)
        if not chunks:
            raise ValueError(f"Chunking produced 0 chunks for '{source.document_title}'.")

        embeddings = generate_embeddings(chunks)
        chroma_doc_id = source.chroma_doc_id or generate_chroma_id_for_source(source)

        store_document_chunks(
            document_id=chroma_doc_id,
            filename=source.document_title,
            user_id=SYSTEM_USER_ID,
            chunks=chunks,
            embeddings=embeddings,
            collection_name=LABOUR_LAW_COLLECTION_NAME,
            metadata={
                "legal_source_id": source.id,
                "content_hash": source.content_hash or "",
                "version": source.version,
                "act_name": source.document_title,
                "category": source.jurisdiction,
                "document_type": source.document_type,
                "jurisdiction": source.jurisdiction,
                "source_url": source.source_url or source.resolved_url or "",
                "source_name": source.source_name,
                "source_pdf": Path(source.file_path).name if source.file_path else source.document_title,
                "effective_date": source.effective_date or "",
                "publication_date": source.publication_date or "",
            },
        )

        source.indexing_status = "INDEXED"
        source.processing_status = "INDEXED"
        source.is_active = True
        source.chunk_count = len(chunks)
        source.chroma_doc_id = chroma_doc_id
        source.error_message = None
        db.commit()
        db.refresh(source)

        return {
            "message": f"Successfully re-indexed '{source.document_title}'.",
            "source_id": source.id,
            "chroma_doc_id": chroma_doc_id,
            "chunk_count": len(chunks),
            "indexing_status": source.indexing_status,
            "is_active": source.is_active,
        }
    except Exception as e:
        logger.exception(f"Retry indexing failed for source {source_id}: {e}")
        source.indexing_status = "INDEX_FAILED"
        source.is_active = False
        source.error_message = f"Retry indexing failed: {str(e)}"
        db.commit()
        db.refresh(source)
        raise RuntimeError(f"Vector indexing failed: {str(e)}")


def reconcile_vector_index(db: Session) -> Dict[str, Any]:
    """
    Reconcile active database records with ChromaDB 'labour_laws' collection.
    Verifies that documents marked is_active=True and indexing_status='INDEXED'
    actually have chunks present in ChromaDB. Detects missing vectors or inconsistent flags.
    """
    from app.services.vector_store_service import _get_collection

    active_sources = db.query(LegalKnowledgeSource).filter(
        LegalKnowledgeSource.is_active == True
    ).all()

    collection = None
    try:
        collection = _get_collection(LABOUR_LAW_COLLECTION_NAME)
    except Exception as e:
        logger.error(f"Cannot connect to ChromaDB during reconciliation: {e}")
        return {
            "status": "ERROR",
            "message": f"Failed to access ChromaDB collection: {str(e)}",
            "active_sources_count": len(active_sources),
            "verified_active": 0,
            "reconciled_inconsistencies": 0,
            "inconsistencies": [{"error": f"ChromaDB unavailable: {str(e)}"}],
        }

    verified_count = 0
    inconsistencies = []

    for source in active_sources:
        if not source.chroma_doc_id:
            source.is_active = False
            source.indexing_status = "INDEX_FAILED"
            source.error_message = "Reconciliation: Active source missing chroma_doc_id."
            inconsistencies.append({
                "source_id": source.id,
                "document_title": source.document_title,
                "issue": "Missing chroma_doc_id; marked inactive.",
            })
            continue

        try:
            chunks = collection.get(where={"document_id": source.chroma_doc_id}, include=[])
            chunk_ids = chunks.get("ids", [])
            if not chunk_ids:
                # Check if document has valid extracted text on disk to attempt auto-repair
                if source.extracted_text_path and Path(source.extracted_text_path).exists() and source.legal_review_status == "APPROVED":
                    try:
                        logger.info(f"Auto-repairing missing Chroma chunks for approved document '{source.document_title}'...")
                        with open(source.extracted_text_path, "r", encoding="utf-8") as tf:
                            raw_t = tf.read()
                        if raw_t.strip():
                            repair_chunks = chunk_document(raw_t)
                            repair_embeds = generate_embeddings(repair_chunks)
                            store_document_chunks(
                                document_id=source.chroma_doc_id,
                                filename=source.document_title,
                                user_id=SYSTEM_USER_ID,
                                chunks=repair_chunks,
                                embeddings=repair_embeds,
                                collection_name=LABOUR_LAW_COLLECTION_NAME,
                                metadata={
                                    "legal_source_id": source.id,
                                    "content_hash": source.content_hash or "",
                                    "version": source.version,
                                    "act_name": source.document_title,
                                    "category": source.jurisdiction,
                                    "document_type": source.document_type,
                                    "jurisdiction": source.jurisdiction,
                                    "source_url": source.source_url or source.resolved_url or "",
                                    "source_name": source.source_name,
                                    "source_pdf": Path(source.file_path).name if source.file_path else source.document_title,
                                },
                            )
                            source.is_active = True
                            source.indexing_status = "INDEXED"
                            source.chunk_count = len(repair_chunks)
                            source.error_message = None
                            verified_count += 1
                            inconsistencies.append({
                                "source_id": source.id,
                                "document_title": source.document_title,
                                "issue": f"Auto-repaired: Generated and inserted {len(repair_chunks)} missing vectors into ChromaDB.",
                            })
                            continue
                    except Exception as rep_err:
                        logger.warning(f"Auto-repair failed for source {source.id}: {rep_err}")

                source.is_active = False
                source.indexing_status = "INDEX_FAILED"
                source.failure_category = "FILE_NOT_FOUND" if not (source.file_path and Path(source.file_path).exists()) else "MISSING_VECTORS"
                source.error_message = "Reconciliation: No chunks found in ChromaDB collection."
                inconsistencies.append({
                    "source_id": source.id,
                    "document_title": source.document_title,
                    "issue": "No chunks found in ChromaDB; marked inactive.",
                })
            else:
                verified_count += 1
                if source.chunk_count != len(chunk_ids):
                    source.chunk_count = len(chunk_ids)
                if source.indexing_status != "INDEXED":
                    source.indexing_status = "INDEXED"
        except Exception as e:
            inconsistencies.append({
                "source_id": source.id,
                "document_title": source.document_title,
                "issue": f"Error verifying Chroma chunks: {str(e)}",
            })

    # Also inspect approved but non-active sources to report their status
    failed_indexing = db.query(LegalKnowledgeSource).filter(
        LegalKnowledgeSource.legal_review_status == "APPROVED",
        LegalKnowledgeSource.indexing_status == "INDEX_FAILED",
    ).count()

    db.commit()

    return {
        "status": "SUCCESS",
        "active_sources_count": len(active_sources),
        "verified_active": verified_count,
        "failed_indexing_count": failed_indexing,
        "reconciled_inconsistencies": len(inconsistencies),
        "inconsistencies": inconsistencies,
    }


def reject_legal_source(
    db: Session,
    source_id: int,
    admin_user: User,
    reason: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Reject a legal document or revoke approval.
    Removes chunks from active ChromaDB 'labour_laws' collection if present.
    """
    source = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.id == source_id).first()
    if not source:
        raise ValueError(f"Legal source with id {source_id} not found.")

    # Remove from ChromaDB if it had been indexed
    if source.chroma_doc_id and source.is_active:
        try:
            delete_document_chunks(
                document_id=source.chroma_doc_id,
                collection_name=LABOUR_LAW_COLLECTION_NAME,
            )
        except Exception as e:
            logger.warning(f"Error removing chunks for rejected document {source_id}: {e}")

    source.legal_review_status = "REJECTED"
    source.is_active = False
    source.reviewed_by_id = admin_user.id
    source.reviewed_at = datetime.now(timezone.utc)
    if reason:
        source.error_message = f"Rejected by admin: {reason}"

    db.commit()
    db.refresh(source)

    # Clean from registry if present
    try:
        registry = _load_registry()
        reg_key = Path(source.file_path).name if source.file_path else source.document_title
        if reg_key in registry:
            del registry[reg_key]
            _save_registry(registry)
    except Exception as e:
        logger.warning(f"Failed to remove rejected doc from registry: {e}")

    return {
        "message": f"Document '{source.document_title}' rejected and removed from active knowledge base.",
        "source_id": source.id,
        "legal_review_status": source.legal_review_status,
        "is_active": source.is_active,
    }


def delete_legal_source(
    db: Session,
    source_id: int,
    admin_user: User,
) -> Dict[str, Any]:
    """Permanently delete a legal source record and its associated data."""
    source = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.id == source_id).first()
    if not source:
        raise ValueError(f"Legal source with id {source_id} not found.")

    # 1. Remove from ChromaDB
    if source.chroma_doc_id:
        try:
            delete_document_chunks(
                document_id=source.chroma_doc_id,
                collection_name=LABOUR_LAW_COLLECTION_NAME,
            )
        except Exception as e:
            logger.warning(f"Failed to delete chroma chunks: {e}")

    # 2. Remove files if local
    if source.file_path and Path(source.file_path).exists():
        try:
            Path(source.file_path).unlink()
        except Exception as e:
            logger.warning(f"Could not unlink source file: {e}")

    if source.extracted_text_path and Path(source.extracted_text_path).exists():
        try:
            Path(source.extracted_text_path).unlink()
        except Exception as e:
            logger.warning(f"Could not unlink extracted text: {e}")

    # 3. Clean registry
    try:
        registry = _load_registry()
        reg_key = Path(source.file_path).name if source.file_path else source.document_title
        if reg_key in registry:
            del registry[reg_key]
            _save_registry(registry)
    except Exception as e:
        logger.warning(f"Could not remove from registry: {e}")

    title = source.document_title
    db.delete(source)
    db.commit()

    return {"message": f"Legal source '{title}' deleted successfully."}
