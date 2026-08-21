"""
chat.py (API layer)

Thin FastAPI routes for Chat CRUD. All business logic lives in
app.services.chat_service — routes only handle request/response
wiring and dependency injection.
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_db, get_current_user
from app.models.user import User
from app.schemas.chat import (
    ChatArchiveResponse,
    ChatCreate,
    ChatUpdate,
    ChatResponse,
    ChatWithMessagesResponse,
)

from app.services.chat_service import (
    delete_chat,
    create_chat,
    get_chat_with_messages,
    list_chats,
    update_chat_title,
)

router = APIRouter(prefix="/chats", tags=["chats"])


@router.post("", response_model=ChatResponse, status_code=status.HTTP_201_CREATED)
def create_chat_endpoint(
    payload: ChatCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_chat(db, current_user, payload.title)


@router.get("", response_model=list[ChatResponse])
def list_chats_endpoint(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_chats(db, current_user)


@router.get("/{chat_id}", response_model=ChatWithMessagesResponse)
def get_chat_endpoint(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_chat_with_messages(db, current_user, chat_id)


@router.patch("/{chat_id}", response_model=ChatResponse)
def update_chat_endpoint(
    chat_id: int,
    payload: ChatUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return update_chat_title(db, current_user, chat_id, payload.title)


@router.delete("/{chat_id}", response_model=dict, status_code=status.HTTP_200_OK)
def delete_chat_endpoint(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    delete_chat(db, current_user, chat_id)

    return {
        "message": "Chat deleted successfully.",
        "chat_id": chat_id,
    }