"""
message.py (API layer)

Dedicated router for Message endpoints -- kept separate from
app/api/chat.py since Chat and Message are distinct resources.

This route's only responsibilities are: validate the request,
authenticate the user, call conversation_service, and return its
result. It has no knowledge of Gemini, ChromaDB, embeddings, OCR, or
retrieval -- all of that lives behind conversation_service /
ai_decision_service.
"""

import logging

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_db, get_current_user
from app.models.user import User
from app.schemas.message import SendMessageRequest, SendMessageResponse
from app.services.conversation_service import send_message

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chats/{chat_id}/messages", tags=["messages"])


@router.post("", response_model=SendMessageResponse, status_code=status.HTTP_201_CREATED)
def send_message_endpoint(
    chat_id: int,
    payload: SendMessageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return send_message(
        db,
        current_user,
        chat_id,
        payload.message,
    )