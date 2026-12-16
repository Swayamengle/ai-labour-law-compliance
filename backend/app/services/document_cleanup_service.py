import logging
import os
from pathlib import Path
from sqlalchemy.orm import Session

from app.core.config import (
    DOCUMENT_CLEANED_DIR,
    DOCUMENT_UPLOADS_DIR,
    EXTRACTED_TMP_DIR,
    resolve_backend_path,
)
from app.models.document import Document
from app.services.vector_store_service import delete_document_chunks

logger = logging.getLogger(__name__)

def delete_document_data(db: Session, document: Document) -> None:
    """
    Safely and permanently deletes all external data for a given document.
    - Removes all vectors from ChromaDB for the document.
    - Physically deletes all document files (upload, extracted temp, cleaned).
    - Finally deletes the Document record from the database.
    """
    doc_id = document.id
    filename = document.filename
    file_path = document.file_path
    text_file_path = document.text_file_path

    # 1. Delete from ChromaDB
    try:
        # Crucially, this only targets the 'employment_contracts' collection 
        # and specifically filters by document_id, ensuring Global Labour Law vectors remain safe.
        delete_document_chunks(document_id=doc_id, collection_name="employment_contracts")
        logger.info(f"Deleted ChromaDB vectors for document_id={doc_id}")
    except Exception as e:
        logger.error(f"Failed to delete ChromaDB chunks for document {doc_id}: {e}")
        
    # 2. Delete physical upload file
    if file_path:
        physical_path = resolve_backend_path(file_path)
        if physical_path.exists():
            try:
                os.remove(physical_path)
                logger.info(f"Deleted uploaded file: {physical_path}")
            except Exception as e:
                logger.error(f"Failed to delete uploaded file {physical_path}: {e}")
                
    # 3. Delete stored text/cleaned file referenced on the document row (only if no other Document references it)
    if text_file_path:
        other_refs = (
            db.query(Document)
            .filter(Document.id != doc_id, Document.text_file_path == text_file_path)
            .count()
        )
        if other_refs == 0:
            text_path = resolve_backend_path(text_file_path)
            if text_path.exists():
                try:
                    os.remove(text_path)
                    logger.info(f"Deleted document text file: {text_path}")
                except Exception as e:
                    logger.error(f"Failed to delete document text file {text_path}: {e}")
        else:
            logger.info(
                f"Preserving shared cleaned text file '{text_file_path}' (referenced by {other_refs} other document(s))"
            )
                
    # 4. Delete any deterministic cleaned file or temp raw extracted file
    if DOCUMENT_CLEANED_DIR.exists():
        for cleaned_file in DOCUMENT_CLEANED_DIR.glob(f"doc_{doc_id}_*.cleaned.txt"):
            try:
                os.remove(cleaned_file)
                logger.info(f"Deleted cleaned text file: {cleaned_file}")
            except Exception as e:
                logger.error(f"Failed to delete cleaned text file {cleaned_file}: {e}")
    if filename:
        for candidate in (
            DOCUMENT_CLEANED_DIR / f"{filename}.cleaned.txt",
            EXTRACTED_TMP_DIR / f"{filename}.txt",
        ):
            if candidate.exists():
                try:
                    os.remove(candidate)
                    logger.info(f"Deleted document artifact: {candidate}")
                except Exception as e:
                    logger.error(f"Failed to delete document artifact {candidate}: {e}")

    # 5. Delete Document record
    try:
        db.delete(document)
        # Flush to ensure dependent associations are cleared, but don't commit yet 
        # as the caller (chat_service or admin_service) manages the final transaction.
        db.flush() 
    except Exception as e:
        logger.error(f"Failed to delete document DB record {doc_id}: {e}")
        raise
