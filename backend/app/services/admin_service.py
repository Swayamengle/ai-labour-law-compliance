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

from app.services.document_cleanup_service import delete_document_data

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
        delete_document_data(db, doc)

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
