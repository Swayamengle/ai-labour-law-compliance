"""
chat_service.py

Business logic for Chat CRUD operations. Follows the same layering
pattern as document_service.py: takes a SQLAlchemy Session plus the
authenticated User, performs ORM queries/commits, and raises
HTTPException directly for user-facing errors. Routes stay thin and
simply delegate here.
"""

import logging

from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.chat import Chat
from app.models.user import User

logger = logging.getLogger(__name__)

DEFAULT_CHAT_TITLE = "New Chat"
CHAT_NOT_FOUND = "Chat not found."


def create_chat(db: Session, current_user: User, title: str | None) -> Chat:
    """
    Create a new chat owned by the authenticated user.
    """

    clean_title = title.strip() if title and title.strip() else DEFAULT_CHAT_TITLE

    # Idempotent logic for completely fresh "New Analysis" chats
    if clean_title == "New Analysis":
        # Lock user to prevent concurrent creation of duplicate chats
        db.query(User).filter(User.id == current_user.id).with_for_update().first()
        existing_empty_chats = (
            db.query(Chat)
            .filter(
                Chat.user_id == current_user.id,
                Chat.title == clean_title,
                Chat.last_message_at.is_(None),
                Chat.is_archived.is_(False)
            )
            .all()
        )
        for c in existing_empty_chats:
            if not c.messages and not c.chat_documents:
                return c

    chat = Chat(
        user_id=current_user.id,
        title=clean_title,
    )

    try:
        db.add(chat)
        db.commit()
        db.refresh(chat)

        logger.info(
            "Created chat id=%s for user_id=%s",
            chat.id,
            current_user.id,
        )

        return chat

    except Exception:
        db.rollback()

        logger.exception(
            "Failed to create chat for user_id=%s",
            current_user.id,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create chat.",
        )


def list_chats(db: Session, current_user: User) -> list[Chat]:
    """
    Return the authenticated user's non-archived chats, sorted by most
    recent activity: last_message_at DESC NULLS LAST, then
    created_at DESC. Backed by the existing
    ix_chats_user_id_last_message_at / ix_chats_user_id_created_at
    indexes.
    """
    chats = (
        db.query(Chat)
        .filter(
            Chat.user_id == current_user.id,
            Chat.is_archived.is_(False),
        )
        .order_by(
            func.coalesce(Chat.last_message_at, Chat.created_at).desc()
        )
        .all()
    )

    return chats


def get_chat_for_user(
    db: Session,
    current_user: User,
    chat_id: int,
) -> Chat:
    """
    Return a non-archived chat belonging to the authenticated user.

    Shared ownership check used by multiple services.

    Raises:
        HTTPException: If the chat doesn't exist, belongs to another
        user, or is archived.
    """
    chat = (
        db.query(Chat)
        .filter(
            Chat.id == chat_id,
            Chat.user_id == current_user.id,
            Chat.is_archived.is_(False),
        )
        .first()
    )

    if chat is None:
        logger.info(
            "Chat id=%s not found or not accessible for user_id=%s",
            chat_id,
            current_user.id,
        )

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=CHAT_NOT_FOUND,
        )

    return chat


def get_chat_with_messages(
    db: Session,
    current_user: User,
    chat_id: int,
) -> Chat:
    """
    Return a chat (with its messages loaded via the existing
    Chat.messages relationship, already ordered by Message.created_at)
    belonging to the authenticated user.
    """
    return get_chat_for_user(db, current_user, chat_id)


def update_chat_title(
    db: Session,
    current_user: User,
    chat_id: int,
    title: str | None,
) -> Chat:
    """
    Update the title of a chat belonging to the authenticated user.
    """
    chat = get_chat_for_user(db, current_user, chat_id)

    if title is not None:
        clean_title = title.strip()
        if clean_title:
            # Clean and truncate if needed (DB column is 150 chars max, let's play safe)
            chat.title = clean_title[:150]
            try:
                db.commit()
                db.refresh(chat)
                logger.info(
                    "Updated chat id=%s title for user_id=%s",
                    chat_id,
                    current_user.id,
                )
            except Exception:
                db.rollback()
                logger.exception("Failed to update chat id=%s", chat_id)
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to update chat.",
                )

    return chat


from app.services.document_cleanup_service import delete_document_data
from app.models.chat_document import ChatDocument
from app.models.document import Document
from sqlalchemy import func

def delete_chat(db: Session, current_user: User, chat_id: int) -> None:
    """
    Hard-delete a chat and its cascade relationships.
    Also removes physical files and ChromaDB vectors for any document
    that was exclusively attached to this chat.
    """
    chat = get_chat_for_user(
        db,
        current_user,
        chat_id,
    )

    try:
        # 1. Identify documents attached to this chat
        chat_docs = db.query(ChatDocument).filter(ChatDocument.chat_id == chat_id).all()
        
        # 2. Check if they belong exclusively to this chat and delete them if they do
        for cd in chat_docs:
            doc_id = cd.document_id
            # Count how many total chats have this document attached
            attachment_count = db.query(func.count(ChatDocument.id)).filter(
                ChatDocument.document_id == doc_id
            ).scalar()
            
            if attachment_count <= 1:
                # Exclusive to this chat, so we can delete the actual document data
                doc = db.query(Document).filter(Document.id == doc_id).first()
                if doc:
                    delete_document_data(db, doc)
            else:
                logger.info(f"Document {doc_id} is shared with other chats, preserving external data.")

        # 3. Delete the chat itself (will cascade to Messages and ChatDocuments)
        db.delete(chat)
        db.commit()

        logger.info(
            "Deleted chat id=%s for user_id=%s",
            chat_id,
            current_user.id,
        )

    except Exception:
        db.rollback()

        logger.exception(
            "Failed to delete chat id=%s",
            chat_id,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete chat.",
        )