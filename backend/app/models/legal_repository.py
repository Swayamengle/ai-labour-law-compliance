from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.base import Base


class LegalRepository(Base):
    """
    Database model for managing approved official legal repositories.
    Allows administrators to configure, edit, enable, disable, and archive official sources.
    """
    __tablename__ = "legal_repositories"

    id = Column(Integer, primary_key=True, index=True)
    repo_key = Column(String(128), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    base_url = Column(String(1024), nullable=False)
    organization = Column(String(255), nullable=False)
    jurisdiction = Column(String(128), nullable=False)  # e.g. "Central", "State - Delhi", etc.
    jurisdiction_region = Column(String(128), nullable=True)  # e.g. "Delhi", "Maharashtra"
    source_category = Column(String(128), nullable=False)  # e.g. "Statutory Repository", "Central Ministry"
    description = Column(Text, nullable=True)
    is_enabled = Column(Boolean, nullable=False, default=True)
    verification_status = Column(String(64), nullable=False, default="VERIFIED")  # "VERIFIED", "UNVERIFIED", "FLAGGED"
    last_verified_at = Column(DateTime(timezone=True), nullable=True)
    is_archived = Column(Boolean, nullable=False, default=False)  # Soft delete

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    sources = relationship("LegalKnowledgeSource", back_populates="repository")
