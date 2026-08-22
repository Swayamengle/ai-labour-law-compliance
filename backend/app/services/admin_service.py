"""
admin_service.py

Business logic for admin-level operations.
"""

import logging
import os
from pathlib import Path
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.document import Document
from app.services.vector_store_service import delete_document_chunks
from app.services.document_service import UPLOAD_DIR, EXTRACTED_DIR, CLEANED_DIR

logger = logging.getLogger(__name__)

def delete_user_account(db: Session, target_user_id: int):
    """
    Permanently deletes a user account and all associated data.
    - Removes all vectors from ChromaDB for the user's documents.
    - Physically deletes all document files (upload, extracted, cleaned).
    - Uses SQLAlchemy cascade delete to remove the User and dependent records
      (Chats, Messages, Documents, ChatDocuments, UserSettings, Tokens).
    """
    user_to_delete = db.query(User).filter(User.id == target_user_id).first()
    if not user_to_delete:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        
    documents = db.query(Document).filter(Document.user_id == target_user_id).all()
    
    # Clean up physical files and vector embeddings for each document
    for doc in documents:
        # Delete from ChromaDB
        try:
            delete_document_chunks(document_id=doc.id, collection_name="employment_contracts")
        except Exception as e:
            logger.error(f"Failed to delete ChromaDB chunks for document {doc.id}: {e}")
            
        # Delete physical upload file
        if doc.file_path:
            # Document file_path is relative like "uploads/filename"
            # We construct the absolute or working-dir relative path properly
            physical_path = Path(doc.file_path)
            if physical_path.exists():
                try:
                    os.remove(physical_path)
                except Exception as e:
                    logger.error(f"Failed to delete uploaded file {physical_path}: {e}")
                    
        # Delete extracted text file
        if doc.text_file_path:
            text_path = Path(doc.text_file_path)
            if text_path.exists():
                try:
                    os.remove(text_path)
                except Exception as e:
                    logger.error(f"Failed to delete extracted text file {text_path}: {e}")
                    
        # Delete cleaned text file
        if doc.filename:
            cleaned_file = CLEANED_DIR / f"{doc.filename}.cleaned.txt"
            if cleaned_file.exists():
                try:
                    os.remove(cleaned_file)
                except Exception as e:
                    logger.error(f"Failed to delete cleaned text file {cleaned_file}: {e}")

    try:
        db.delete(user_to_delete)
        db.commit()
    except Exception as e:
        db.rollback()
        logger.exception(f"Failed to delete user {target_user_id} from database")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail="Failed to complete user deletion."
        )
