"""
Pydantic schemas for Chat CRUD endpoints.

Mirrors the existing style in app/schemas/document.py and
app/schemas/user.py: plain BaseModel response schemas with
ConfigDict(from_attributes=True) for ORM -> schema conversion.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.message import MessageRole


class ChatCreate(BaseModel):
    """Request body for POST /chats. Title is optional/blank-safe."""

    title: Optional[str] = None


class ChatUpdate(BaseModel):
    """Request body for PATCH /chats/{chat_id}."""

    title: Optional[str] = None


class MessageResponse(BaseModel):
    id: int
    chat_id: int
    role: MessageRole
    content: str
    response_metadata: Optional[dict] = None
    generation_time_ms: Optional[int] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatResponse(BaseModel):
    id: int
    user_id: int
    title: Optional[str] = None
    is_archived: bool
    created_at: datetime
    updated_at: datetime
    last_message_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ChatWithMessagesResponse(ChatResponse):
    """Used by GET /chats/{chat_id} — chat details plus its messages."""

    messages: list[MessageResponse] = Field(default_factory=list)


class ChatArchiveResponse(BaseModel):
    """Success payload returned by DELETE /chats/{chat_id} (soft delete)."""

    message: str
    chat_id: int