"""
chat_document.py (API layer)

Thin router for Chat <-> Document attachment. All business logic
lives in app.services.chat_document_service -- this file only
validates/authenticates and delegates.
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_db, get_current_user
from app.models.user import User
from app.schemas.chat_document import (
    AttachDocumentRequest,
    ChatDocumentResponse,
    DetachDocumentResponse,
)
from app.services.chat_document_service import (
    attach_document,
    list_chat_documents,
    detach_document,
)


router = APIRouter(prefix="/chats/{chat_id}/documents", tags=["chat-documents"])


@router.post("", response_model=ChatDocumentResponse, status_code=status.HTTP_201_CREATED)
def attach_document_endpoint(
    chat_id: int,
    payload: AttachDocumentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return attach_document(
        db,
        current_user,
        chat_id,
        payload.document_id,
    )


@router.get("", response_model=list[ChatDocumentResponse])
def list_documents_endpoint(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_chat_documents(
        db,
        current_user,
        chat_id,
    )


@router.delete(
    "/{document_id}",
    response_model=DetachDocumentResponse,
    status_code=status.HTTP_200_OK,
)
def detach_document_endpoint(
    chat_id: int,
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    detach_document(
        db,
        current_user,
        chat_id,
        document_id,
    )

    return DetachDocumentResponse(
        message="Document detached successfully.",
        chat_id=chat_id,
        document_id=document_id,
    )