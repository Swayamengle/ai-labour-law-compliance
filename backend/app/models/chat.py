"""
Chat model.

A Chat is a conversation thread owned by a User. It may contain zero,
one, or many Messages, and zero, one, or many attached Documents
(via ChatDocument). Documents are never owned by a Chat — they are
independently owned by the User and merely *linked* to chats.

NOTE ON ASSUMPTIONS:
- Uses Integer primary keys to match your existing User and Document
  models.
- Assumes your declarative Base is importable as `from app.db.base import Base`.
  Adjust the import to match your actual project layout.
"""
from typing import TYPE_CHECKING
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base # TODO: adjust import path to match your project

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.message import Message
    from app.models.chat_document import ChatDocument

class Chat(Base):
    """
    A single conversation thread between a User and the assistant.

    Design notes:
    - `title` is nullable and can be auto-generated from the first message
      later (ChatGPT-style), or left null and rendered as "New chat" in UI.
    - `is_archived` is a soft-delete / hide flag. We avoid hard deletes on
      Chat from user-facing "delete" actions in most product designs, but
      the model still supports a real cascading DB delete if you want one
      (e.g. for GDPR-style data removal), via the cascade config below.
    - No direct link to any "labour law KB" here — that knowledge base is
      global/shared and queried at retrieval time, not modeled per-chat.
    """

    __tablename__ = "chats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    title: Mapped[str | None] = mapped_column(String(255), nullable=True)

    is_archived: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Denormalized convenience field: bumped by application logic whenever
    # a new Message is inserted into this chat. Lets chat-list views sort
    # by recency without joining against `messages`. Not auto-maintained
    # by the DB — set it explicitly in your message-creation service.
    last_message_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # --- Relationships -----------------------------------------------
    user: Mapped["User"] = relationship(back_populates="chats")

    messages: Mapped[list["Message"]] = relationship(
        back_populates="chat",
        cascade="all, delete-orphan",
        order_by="Message.created_at",
        passive_deletes=True,
    )

    chat_documents: Mapped[list["ChatDocument"]] = relationship(
        back_populates="chat",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    __table_args__ = (
        Index("ix_chats_user_id_created_at", "user_id", "created_at"),
        # Supports "fetch this user's chats ordered by most recent activity"
        # (chat-list / sidebar view) without a table scan or separate sort.
        Index("ix_chats_user_id_last_message_at", "user_id", "last_message_at"),
    )

    def __repr__(self) -> str:
        return f"<Chat id={self.id} user_id={self.user_id} title={self.title!r}>"