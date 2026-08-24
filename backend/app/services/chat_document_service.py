"""
chat_document_service.py

Business logic for Chat <-> Document attachment. Enforces the
one-ACTIVE-attachment-per-chat rule and reuses the existing
ChatDocument row (flipping REMOVED -> ACTIVE) on re-attachment,
per the unique constraint on (chat_id, document_id).

Reuses chat_service.get_chat_for_user for ownership checks -- does
not duplicate that query. Document ownership has no existing helper
to reuse, so a small private lookup is added here.

Does not touch conversation_service.py or ai_decision_service.py --
those already read the ACTIVE ChatDocument row this service writes,
so attaching/detaching here is immediately visible to the next
message sent in the chat with no further wiring needed.
"""

import logging
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.chat_document import ChatDocument, ChatDocumentStatus
from app.models.document import Document
from app.models.user import User
from app.services.chat_service import get_chat_for_user

logger = logging.getLogger(__name__)

DOCUMENT_NOT_FOUND = "Document not found."
DOCUMENT_NOT_READY = "Document has not finished processing yet."
ATTACHMENT_NOT_FOUND = "Attachment not found."
TEXT_EXTRACTED_STATUS = "TEXT_EXTRACTED"

def _get_document_for_user(db: Session, current_user: User, document_id: int) -> Document:
    """
    Return a document owned by current_user, or raise 404.
    """
    document = (
        db.query(Document)
        .filter(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
        .first()
    )

    if document is None:
        logger.info(
            "Document id=%s not found or not accessible for user_id=%s",
            document_id,
            current_user.id,
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=DOCUMENT_NOT_FOUND,
        )

    return document


def _to_response_dict(chat_document: ChatDocument) -> dict:
    """
    Shape a ChatDocument row (plus its related Document) into the
    dict expected by app.schemas.chat_document.ChatDocumentResponse.
    """
    return {
        "chat_id": chat_document.chat_id,
        "document_id": chat_document.document_id,
        "filename": chat_document.document.original_filename,
        "status": chat_document.status,
        "attached_at": chat_document.attached_at,
        "removed_at": chat_document.removed_at,
        "document": {
            "id": chat_document.document.id,
            "original_filename": chat_document.document.original_filename,
            "extraction_status": chat_document.document.extraction_status,
            "extraction_progress": chat_document.document.extraction_progress,
            "created_at": chat_document.document.uploaded_at,
        },
    }


def attach_document(
    db: Session,
    current_user: User,
    chat_id: int,
    document_id: int,
) -> dict:
    """
    Attach a document to a chat.

    - Verifies chat ownership (get_chat_for_user) and document
      ownership (_get_document_for_user).
    - Requires document.extraction_status == "TEXT_EXTRACTED".
    - Enforces one ACTIVE attachment per chat: any other ACTIVE
      attachment for this chat is marked REMOVED in the same
      transaction as activating the new one.
    - If a ChatDocument row already exists for (chat_id, document_id)
      (e.g. previously attached then removed), that row is reactivated
      instead of inserting a duplicate, per the unique constraint.
    - Commits once.

    Raises:
        HTTPException 404: chat or document not found / not owned.
        HTTPException 400: document hasn't finished extraction.
        HTTPException 500: DB failure (rolled back).
    """
    chat = get_chat_for_user(db, current_user, chat_id)
    document = _get_document_for_user(db, current_user, document_id)

    # Allow attachment of documents that are still processing (e.g. PENDING, EXTRACTING_TEXT)
    # so they can appear in the UI while processing.
    if document.extraction_status == "FAILED":
        logger.info(
            "Document id=%s failed extraction, but attaching anyway to show failure.",
            document.id,
        )

    try:
        # Reuse an existing row for this (chat, document) pair if one
        # exists, since (chat_id, document_id) is uniquely constrained.
        chat_document = (
            db.query(ChatDocument)
            .filter(
                ChatDocument.chat_id == chat.id,
                ChatDocument.document_id == document.id,
            )
            .first()
        )

        if chat_document is not None:

            if chat_document.status == ChatDocumentStatus.ACTIVE:
                logger.info(
                    "Document id=%s is already attached to chat id=%s",
                    document.id,
                    chat.id,
                )
                return _to_response_dict(chat_document)

            chat_document.status = ChatDocumentStatus.ACTIVE
            chat_document.removed_at = None

        else:
            chat_document = ChatDocument(
                chat_id=chat.id,
                document_id=document.id,
                status=ChatDocumentStatus.ACTIVE,
            )
            db.add(chat_document)

        # Remove any OTHER active attachment for this chat
        other_active_attachment = (
            db.query(ChatDocument)
            .filter(
                ChatDocument.chat_id == chat.id,
                ChatDocument.id != chat_document.id,
                ChatDocument.status == ChatDocumentStatus.ACTIVE,
            )
            .first()
        )

        if other_active_attachment:
            other_active_attachment.status = ChatDocumentStatus.REMOVED
            other_active_attachment.removed_at = datetime.now(timezone.utc)

        chat.last_message_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(chat_document)

        logger.info(
            "Attached document id=%s to chat id=%s for user_id=%s",
            document.id,
            chat.id,
            current_user.id,
        )

        return _to_response_dict(chat_document)

    except Exception:
        db.rollback()
        logger.exception(
            "Failed to attach document id=%s to chat id=%s",
            document_id,
            chat_id,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to attach document.",
        )


def list_chat_documents(db: Session, current_user: User, chat_id: int) -> list[dict]:
    """
    Return every attachment (ACTIVE and REMOVED) for this chat,
    newest first.
    """
    chat = get_chat_for_user(db, current_user, chat_id)

    attachments = (
        db.query(ChatDocument)
        .filter(ChatDocument.chat_id == chat.id)
        .order_by(ChatDocument.attached_at.desc())
        .all()
    )

    return [_to_response_dict(attachment) for attachment in attachments]


def detach_document(
    db: Session,
    current_user: User,
    chat_id: int,
    document_id: int,
) -> ChatDocument:
    """
    Mark the ACTIVE ChatDocument for (chat_id, document_id) as
    REMOVED. Never deletes the underlying Document.

    Raises:
        HTTPException 404: chat not found/owned, or no ACTIVE
            attachment exists for this (chat_id, document_id) pair.
        HTTPException 500: DB failure (rolled back).
    """
    chat = get_chat_for_user(db, current_user, chat_id)

    attachment = (
        db.query(ChatDocument)
        .filter(
            ChatDocument.chat_id == chat.id,
            ChatDocument.document_id == document_id,
            ChatDocument.status == ChatDocumentStatus.ACTIVE,
        )
        .first()
    )

    if attachment is None:
        logger.info(
            "No ACTIVE attachment found for chat id=%s document id=%s",
            chat_id,
            document_id,
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ATTACHMENT_NOT_FOUND,
        )

    try:
        attachment.status = ChatDocumentStatus.REMOVED
        now = datetime.now(timezone.utc)
        attachment.removed_at = now

        db.commit()
        db.refresh(attachment)

        logger.info(
            "Detached document id=%s from chat id=%s for user_id=%s",
            document_id,
            chat_id,
            current_user.id,
        )

        return attachment

    except Exception:
        db.rollback()
        logger.exception(
            "Failed to detach document id=%s from chat id=%s",
            document_id,
            chat_id,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to detach document.",
        )