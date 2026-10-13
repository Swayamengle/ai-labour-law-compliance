from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.base import Base


class LegalCoverageRequirement(Base):
    """
    Tracks required statutory enactments, rules, and notifications that
    the LexJuris legal knowledge base expects to have across Indian labour law domains.
    Enables administrators to detect gaps, outdated material, and missing compliance coverage.
    """
    __tablename__ = "legal_coverage_requirements"

    id = Column(Integer, primary_key=True, index=True)
    compliance_topic = Column(String(128), nullable=False, index=True)
    # e.g. "Wages & Remuneration", "Social Security & Welfare", "Industrial Relations", "Occupational Safety & Health", "State Shops & Commercial Establishments"

    title = Column(String(255), nullable=False)
    instrument_type = Column(String(64), nullable=False)  # "Act", "Rules", "Notification", "Order", "Code"
    jurisdiction = Column(String(128), nullable=False)  # "Central", "State - Delhi", "State - Maharashtra", "State - Karnataka"
    region_state = Column(String(128), nullable=True)
    issuing_authority = Column(String(255), nullable=False)
    statutory_reference = Column(String(255), nullable=True)  # e.g. "Act No. 29 of 2019"
    is_mandatory = Column(Boolean, nullable=False, default=True)
    description = Column(Text, nullable=True)

    # Status tracking against current knowledge base
    # States: REQUIRED_MISSING, DOWNLOAD_FAILED, PENDING_REVIEW, APPROVED_INDEXED, OUTDATED, NEEDS_RECOVERY
    status = Column(String(64), nullable=False, default="REQUIRED_MISSING", index=True)

    matched_source_id = Column(Integer, ForeignKey("legal_sources.id", ondelete="SET NULL"), nullable=True)
    matched_source = relationship("LegalKnowledgeSource")

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
