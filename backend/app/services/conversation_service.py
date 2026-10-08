"""
conversation_service.py

Orchestrates a single "send a message in a chat" turn:
ownership check -> persist user message -> load history -> load the
chat's active document (if any) -> delegate the actual answer
generation to ai_decision_service -> persist assistant message ->
update chat.last_message_at.

This is the ONLY layer that knows both "Chat/Message" and "AI
generation" exist at the same time. It does not talk to Gemini,
ChromaDB, embeddings, or OCR directly -- all of that is reached
through ai_decision_service (which itself reuses the existing
rag_service / gemini_service, unchanged).

Commit strategy (deliberate, per architecture review):
  - The user's message is committed immediately after being saved.
    If AI generation subsequently fails, the user's message still
    exists.
  - The assistant's message and the chat's last_message_at update are
    committed together, in a second transaction.
"""

import logging
import re
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

def _clean_chat_title(text: str) -> str:
    text = text.strip()
    text = re.sub(r'\s+', ' ', text)
    prefixes = [
        r"^can you\b", r"^could you\b", r"^please\b", 
        r"^tell me\b", r"^i want to know\b", r"^analyze\b"
    ]
    for prefix in prefixes:
        text = re.sub(prefix, "", text, flags=re.IGNORECASE).strip()
    if not text:
        return "New Chat"
    text = text[0].upper() + text[1:]
    if len(text) > 150:
        text = text[:150].strip()
    return text

from app.models.chat_document import ChatDocument, ChatDocumentStatus
from app.models.document import Document
from app.models.message import Message, MessageRole
from app.models.user import User
from app.services import ai_decision_service
from app.services.chat_service import get_chat_for_user
from app.api import chat

logger = logging.getLogger(__name__)

HISTORY_LIMIT = 20


def _load_recent_history(db: Session, chat_id: int, limit: int) -> list[Message]:
    """
    Return up to `limit` most recent Message rows for this chat,
    ordered oldest-first (ready to feed straight into a prompt).
    """
    recent_desc = (
        db.query(Message)
        .filter(Message.chat_id == chat_id)
        .order_by(Message.created_at.desc())
        .limit(limit)
        .all()
    )

    return list(reversed(recent_desc))


def _load_active_document(db: Session, chat_id: int) -> Document | None:
    """
    Return the single ACTIVE document attached to this chat, if any.

    v1 constraint: only one ChatDocument should be ACTIVE per chat at
    a time (enforced by the future attach/detach endpoints). This
    query is defensive: if more than one is somehow ACTIVE, the most
    recently attached one is used and a warning is logged, rather than
    failing the request.
    """
    active_chat_documents = (
        db.query(ChatDocument)
        .filter(ChatDocument.chat_id == chat_id)
        .filter(ChatDocument.status == ChatDocumentStatus.ACTIVE)
        .order_by(ChatDocument.attached_at.desc())
        .all()
    )

    if not active_chat_documents:
        return None

    if len(active_chat_documents) > 1:
        logger.warning(
            "Chat id=%s has %d ACTIVE documents; expected at most 1. "
            "Using the most recently attached one.",
            chat_id,
            len(active_chat_documents),
        )

    document = active_chat_documents[0].document

    if document.extraction_status != "TEXT_EXTRACTED":
        logger.info(
            "Active document id=%s for chat id=%s is not ready "
            "(extraction_status=%s); ignoring for this turn.",
            document.id,
            chat_id,
            document.extraction_status,
        )
        return None

    return document


def send_message(
    db: Session,
    current_user: User,
    chat_id: int,
    message_text: str,
) -> dict:
    """
    Handle one full "user sends a message" turn for a chat. Returns a
    dict shaped for app.schemas.message.SendMessageResponse.

    Raises:
        HTTPException 404: chat doesn't exist / isn't owned by the
            user / is archived.
        HTTPException 502: AI answer generation failed. The user's
            message is still persisted at this point.
    """
    chat = get_chat_for_user(db, current_user, chat_id)

    # --- Commit #1: persist the user's message immediately ---------
    user_message = Message(
        chat_id=chat.id,
        role=MessageRole.USER,
        content=message_text,
    )
    db.add(user_message)

    try:
        db.commit()
    except Exception:
        db.rollback()
        logger.exception(
            "Failed to save user message for chat id=%s (user_id=%s).",
            chat.id,
            current_user.id,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save your message. Please try again.",
        )

    db.refresh(user_message)

    logger.info(
        "Saved user message id=%s in chat id=%s", user_message.id, chat.id
    )
    
    if chat.title is None or chat.title in ("New Chat", "New Analysis"):
        chat.title = _clean_chat_title(message_text)
        db.commit()
        db.refresh(chat)

    history = _load_recent_history(db, chat.id, HISTORY_LIMIT)

    # The current user message is passed separately as `question`,
    # so remove it from the history to avoid duplicating it in the prompt.
    if history and history[-1].id == user_message.id:
        history.pop()

    active_chat_documents = (
        db.query(ChatDocument)
        .filter(ChatDocument.chat_id == chat.id)
        .filter(ChatDocument.status == ChatDocumentStatus.ACTIVE)
        .all()
    )
    
    is_processing = False
    processing_statuses = {"PENDING", "EXTRACTING_TEXT", "PROCESSING", "GENERATING_EMBEDDINGS", "STORING_DOCUMENT"}
    
    for cd in active_chat_documents:
        if cd.document and cd.document.extraction_status in processing_statuses:
            is_processing = True
            break
            
    if is_processing:
        # READINESS GATE
        # Commit #2: assistant message with wait key
        assistant_message = Message(
            chat_id=chat.id,
            role=MessageRole.ASSISTANT,
            content="PROCESSING_WAIT_MESSAGE",
            response_metadata={"mode": "system", "sources": []},
        )
        db.add(assistant_message)
        chat.last_message_at = datetime.now(timezone.utc)
        
        try:
            db.commit()
            db.refresh(assistant_message)
            db.refresh(chat)
        except Exception:
            db.rollback()
            logger.exception("Failed to save assistant processing message for chat id=%s.", chat.id)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Generated a response but failed to save it. Please try again.",
            )
            
        return {
            "message_id": assistant_message.id,
            "chat_id": chat.id,
            "content": "Please wait while your document is being scanned. I'll be able to answer questions about it once processing is complete.",
            "mode": "system",
            "sources": [],
            "created_at": assistant_message.created_at,
            "last_message_at": chat.last_message_at,
        }

    active_document = _load_active_document(db, chat.id)

    try:
        preferred_language = current_user.settings.preferred_language if current_user.settings else "en"
    except Exception:
        preferred_language = "en"
        
    try:
        result = ai_decision_service.resolve_answer(
            question=message_text,
            history=history,
            active_document=active_document,
            preferred_language=preferred_language,
        )
    except Exception as e:
        logger.exception(
            "AI generation failed for chat id=%s (user message id=%s preserved).",
            chat.id,
            user_message.id,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to generate a response. Please try again.",
        ) from e

    # --- Commit #2: assistant message + last_message_at together ---
    metadata = {
        "mode": result["mode"],
        "sources": result["sources"],
    }
    if result.get("response_metadata"):
        metadata.update(result["response_metadata"])

    assistant_message = Message(
        chat_id=chat.id,
        role=MessageRole.ASSISTANT,
        content=result["answer"],
        response_metadata=metadata,
    )
    db.add(assistant_message)

    chat.last_message_at = datetime.now(timezone.utc)

    try:
        db.commit()
    except Exception:
        db.rollback()
        logger.exception(
            "Failed to save assistant message for chat id=%s "
            "(AI answer was generated but not persisted).",
            chat.id,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Generated a response but failed to save it. Please try again.",
        )

    db.refresh(assistant_message)
    db.refresh(chat)

    logger.info(
        "Saved assistant message id=%s in chat id=%s (mode=%s)",
        assistant_message.id,
        chat.id,
        result["mode"],
    )

    return {
        "message_id": assistant_message.id,
        "chat_id": chat.id,
        "content": assistant_message.content,
        "mode": result["mode"],
        "sources": result["sources"],
        "created_at": assistant_message.created_at,
        "last_message_at": chat.last_message_at,
    }


def generate_compliance_report_for_chat(
    db: Session,
    current_user: User,
    chat_id: int,
) -> dict:
    chat = get_chat_for_user(db, current_user, chat_id)
    active_document = _load_active_document(db, chat.id)
    
    if not active_document:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You need to upload and select a document first before I can generate a compliance report.",
        )

    # Persist the user's pseudo-message requesting the report
    user_message = Message(
        chat_id=chat.id,
        role=MessageRole.USER,
        content="Generate Compliance Report",
    )
    db.add(user_message)
    db.commit()
    db.refresh(user_message)
    
    logger.info("Generating explicit compliance report for document_id=%s.", active_document.id)
    
    from app.services.compliance_service import generate_compliance_report
    import asyncio
    try:
        findings_obj = asyncio.run(generate_compliance_report(active_document.id))
        cached_findings = [f.model_dump() for f in findings_obj]
    except Exception as e:
        logger.exception("Failed to generate compliance report.")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to generate compliance report. Please try again."
        ) from e

    metadata = {
        "mode": "pdf_export",
        "type": "compliance_report",
        "findings": cached_findings
    }

    assistant_message = Message(
        chat_id=chat.id,
        role=MessageRole.ASSISTANT,
        content="Your compliance report has been generated and is ready to download.\n\n[Download PDF Report](/api/chats/current/messages/current/pdf)",
        response_metadata=metadata,
    )
    db.add(assistant_message)
    chat.last_message_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(assistant_message)
    db.refresh(chat)

    return {
        "message_id": assistant_message.id,
        "chat_id": chat.id,
        "content": assistant_message.content,
        "mode": "pdf_export",
        "sources": [],
        "created_at": assistant_message.created_at,
        "last_message_at": chat.last_message_at,
    }