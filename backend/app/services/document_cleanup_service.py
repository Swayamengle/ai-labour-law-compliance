import logging
import os
from pathlib import Path
from sqlalchemy.orm import Session

from app.models.document import Document
from app.services.vector_store_service import delete_document_chunks
from app.services.document_service import UPLOAD_DIR, EXTRACTED_DIR, CLEANED_DIR

logger = logging.getLogger(__name__)

def delete_document_data(db: Session, document: Document) -> None:
    """
    Safely and permanently deletes all external data for a given document.
    - Removes all vectors from ChromaDB for the document.
    - Physically deletes all document files (upload, extracted, cleaned).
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
        physical_path = Path(file_path)
        if physical_path.exists():
            try:
                os.remove(physical_path)
                logger.info(f"Deleted uploaded file: {physical_path}")
            except Exception as e:
                logger.error(f"Failed to delete uploaded file {physical_path}: {e}")
                
    # 3. Delete extracted text file
    if text_file_path:
        text_path = Path(text_file_path)
        if text_path.exists():
            try:
                os.remove(text_path)
                logger.info(f"Deleted extracted text file: {text_path}")
            except Exception as e:
                logger.error(f"Failed to delete extracted text file {text_path}: {e}")
                
    # 4. Delete cleaned text file
    if filename:
        cleaned_file = CLEANED_DIR / f"{filename}.cleaned.txt"
        if cleaned_file.exists():
            try:
                os.remove(cleaned_file)
                logger.info(f"Deleted cleaned text file: {cleaned_file}")
            except Exception as e:
                logger.error(f"Failed to delete cleaned text file {cleaned_file}: {e}")

    # 5. Delete Document record
    try:
        db.delete(document)
        # Flush to ensure dependent associations are cleared, but don't commit yet 
        # as the caller (chat_service or admin_service) manages the final transaction.
        db.flush() 
    except Exception as e:
        logger.error(f"Failed to delete document DB record {doc_id}: {e}")
        raise
