from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.base import Base


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)

    filename = Column(String, nullable=False)
    original_filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_size = Column(Integer, nullable=False)
    content_type = Column(String, nullable=False)

    # PDF Text Extraction Metadata
    text_file_path = Column(String, nullable=True)
    page_count = Column(Integer, nullable=True)
    extraction_status = Column(String, nullable=False, server_default="PENDING")
    extraction_progress = Column(Integer, nullable=False, server_default="0")

    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    user = relationship(
        "User",
        back_populates="documents",
    )

    chat_documents = relationship(
        "ChatDocument",
        back_populates="document",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )