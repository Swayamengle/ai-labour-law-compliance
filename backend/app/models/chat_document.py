"""
ChatDocument model.

Join table linking a Chat to a Document that has been "attached" to it.
This is deliberately a full model (not a bare association table) because
it needs its own lifecycle metadata: when it was attached, when it was
detached, and later its own per-chat processing status.

A Document is owned by the User (independent of any chat) and can be
attached to multiple chats over time; removing it from one chat must
never delete the underlying Document or its embeddings/vector-store
entries.
"""

import enum
from typing import TYPE_CHECKING
from datetime import datetime

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.chat import Chat
    from app.models.document import Document


class ChatDocumentStatus(str, enum.Enum):
    """
    Per-chat attachment status. Distinct from any global Document
    processing status (OCR/embedding), which lives on Document itself.
    This tracks whether the document is currently "in scope" for RAG
    retrieval within this specific chat.
    """

    ACTIVE = "active"
    REMOVED = "removed"


class ChatDocument(Base):
    """
    Attachment record linking a Document to a Chat.

    Design notes:
    - Soft-detach via `status` + `removed_at` rather than row deletion,
      so conversation history ("what documents were visible when the
      assistant answered this question") remains reconstructable. Hard
      deletion still happens automatically if the parent Chat or the
      parent Document is deleted (cascade), since at that point the
      attachment record is meaningless on its own.
    - Unique constraint on (chat_id, document_id) prevents duplicate
      attachment rows for the same pair; re-attaching after removal
      should flip `status` back to ACTIVE and clear `removed_at` rather
      than inserting a second row.
    """

    __tablename__ = "chat_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    chat_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("chats.id", ondelete="CASCADE"),
        nullable=False,
    )

    document_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
    )

    status: Mapped[ChatDocumentStatus] = mapped_column(
        Enum(ChatDocumentStatus, name="chat_document_status"),
        nullable=False,
        default=ChatDocumentStatus.ACTIVE,
        server_default=ChatDocumentStatus.ACTIVE.value,
    )

    attached_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    removed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # --- Relationships -----------------------------------------------
    chat: Mapped["Chat"] = relationship(back_populates="chat_documents")
    document: Mapped["Document"] = relationship(back_populates="chat_documents")

    __table_args__ = (
        UniqueConstraint("chat_id", "document_id", name="uq_chat_document_pair"),
        Index("ix_chat_documents_chat_id_status", "chat_id", "status"),
        Index("ix_chat_documents_document_id", "document_id"),
    )

    def __repr__(self) -> str:
        return (
            f"<ChatDocument chat_id={self.chat_id} "
            f"document_id={self.document_id} status={self.status}>"
        )