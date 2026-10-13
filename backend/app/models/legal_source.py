from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.base import Base


class LegalKnowledgeSource(Base):
    __tablename__ = "legal_sources"

    id = Column(Integer, primary_key=True, index=True)
    # The actual public webpage or document URL (can be null for bundled or offline sources)
    source_url = Column(String(1024), nullable=True, index=True)
    resolved_url = Column(String(1024), nullable=True)  # Final URL after redirects
    source_name = Column(String(255), nullable=False)
    source_type = Column(String(64), nullable=False, default="OFFICIAL_WEB")  # OFFICIAL_WEB, DIRECT_PDF, BUNDLED, MANUAL_UPLOAD
    source_verification_status = Column(String(64), nullable=False, default="UNVERIFIED")  # VERIFIED, UNVERIFIED, FLAGGED, OFFICIAL_DOMAIN

    document_title = Column(String(512), nullable=False)
    jurisdiction = Column(String(128), nullable=False)
    document_type = Column(String(64), nullable=False)  # Act, Rules, Notification, Amendment, Draft, Gazette, Consolidated Legislation
    publication_date = Column(String(64), nullable=True)
    effective_date = Column(String(64), nullable=True)
    retrieval_date = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    content_hash = Column(String(64), nullable=False, index=True)  # SHA-256

    # Safe local identifier for browser access (never expose raw filesystem paths)
    local_document_ref = Column(String(255), nullable=True, index=True)
    file_path = Column(String(1024), nullable=True)  # Internal filesystem path
    extracted_text_path = Column(String(1024), nullable=True)

    # Repository reference
    repository_id = Column(Integer, ForeignKey("legal_repositories.id", ondelete="SET NULL"), nullable=True)

    # Version tracking
    version = Column(Integer, nullable=False, default=1)
    previous_version_id = Column(Integer, ForeignKey("legal_sources.id", ondelete="SET NULL"), nullable=True)

    # Processing, Legal Review, and Technical Indexing status
    processing_status = Column(String(64), nullable=False, default="DISCOVERED")  # DISCOVERED, DOWNLOADED, DOWNLOAD_FAILED, EXTRACTED, EXTRACTION_FAILED
    legal_review_status = Column(String(64), nullable=False, default="PENDING_REVIEW")  # PENDING_REVIEW, APPROVED, REJECTED
    indexing_status = Column(String(64), nullable=False, default="NOT_INDEXED")  # NOT_INDEXED, INDEXING, INDEXED, INDEX_FAILED
    error_message = Column(Text, nullable=True)

    # Download Diagnostics & Alternative-Source Recovery
    http_status = Column(Integer, nullable=True)
    failure_category = Column(String(64), nullable=True)  # HTTP_404, HTTP_403, SSL_ERROR, TIMEOUT, HTML_ERROR_PAGE, etc.
    download_attempts = Column(Integer, nullable=False, default=1)
    last_attempted_at = Column(DateTime(timezone=True), nullable=True)
    alternative_source_url = Column(String(1024), nullable=True)

    # Document identification & Manual upload provenance
    gazette_notification_number = Column(String(255), nullable=True)
    issuing_authority = Column(String(255), nullable=True)
    upload_reason = Column(Text, nullable=True)

    # Metrics & active RAG linkage
    page_count = Column(Integer, nullable=True, default=0)
    chunk_count = Column(Integer, nullable=True, default=0)
    chroma_doc_id = Column(Integer, nullable=True, index=True)
    # is_active must ONLY be True if legal_review_status == APPROVED AND indexing_status == INDEXED
    is_active = Column(Boolean, nullable=False, default=False)

    # Review audit
    reviewed_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    previous_version = relationship("LegalKnowledgeSource", remote_side=[id], backref="next_versions")
    reviewer = relationship("User", foreign_keys=[reviewed_by_id])
    repository = relationship("LegalRepository", back_populates="sources")

    @property
    def can_view_document(self) -> bool:
        if not self.file_path:
            return False
        from pathlib import Path
        return Path(self.file_path).exists()

    @property
    def can_open_source(self) -> bool:
        if not self.source_url:
            return False
        url_lower = self.source_url.lower()
        return url_lower.startswith("http://") or url_lower.startswith("https://")
