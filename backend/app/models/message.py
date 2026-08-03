"""
Message model.

A Message is a single turn in a Chat, authored either by the user or
the assistant (or, in future, a system-level note). Messages are
intentionally NOT directly foreign-keyed to Document or chunk records:
citations/RAG-source tracking will be stored in `response_metadata`
(JSONB) so that the shape of a "citation" can evolve (document-level,
chunk-level, page-level, labour-law-section-level) without requiring
a schema migration on this table.
"""

import enum
from typing import TYPE_CHECKING
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Index, Integer, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
if TYPE_CHECKING:
    from app.models.chat import Chat


class MessageRole(str, enum.Enum):
    """
    Standard chat-completion roles. `SYSTEM` is included now even though
    you may not use it this sprint — useful for injecting compliance-
    engine or clause-comparison "system notes" into a thread later.
    """

    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class Message(Base):
    """
    A single message within a Chat.

    Design notes:
    - `content` is plain text (the rendered message). We do not store
      markdown vs. plaintext distinction here; that's a rendering concern.
    - `response_metadata` is a free-form JSONB column intended for:
        * RAG citations (documents / labour-law sections used)
        * token usage / model name / latency (observability)
        * compliance-engine or clause-comparison structured output
      Keeping this generic avoids a schema migration every time a new
      "kind" of AI output is introduced. Once a specific shape stabilizes
      (e.g. citations), it can be promoted to its own normalized table
      (e.g. `Citation`) that FKs back to `Message.id` without breaking
      existing rows.
    - No `parent_message_id` yet (i.e. no branching/threading support).
      Deliberately omitted — add it later if you support edit-and-regenerate
      branches; adding a nullable self-referential FK is non-breaking.
    """

    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    chat_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("chats.id", ondelete="CASCADE"),
        nullable=False,
    )

    role: Mapped[MessageRole] = mapped_column(
        Enum(MessageRole, name="message_role"), nullable=False
    )

    content: Mapped[str] = mapped_column(Text, nullable=False)

    # Structured, extensible slot for citations / usage stats / AI-feature
    # output. Nullable because plain user messages won't populate it.
    # NOTE: deliberately named `response_metadata`, not `metadata` — the
    # latter collides with SQLAlchemy's reserved Declarative attribute.
    response_metadata: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # How long the AI took to generate this message, in milliseconds.
    # Nullable: irrelevant for USER-role messages, only populated for
    # ASSISTANT-role messages. Useful for observability/latency dashboards
    # once the compliance/RAG pipeline gets more complex.
    generation_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # --- Relationships -----------------------------------------------
    chat: Mapped["Chat"] = relationship(back_populates="messages")

    __table_args__ = (
        # Hottest query pattern: "give me messages for chat X in order".
        Index("ix_messages_chat_id_created_at", "chat_id", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<Message id={self.id} chat_id={self.chat_id} role={self.role}>"