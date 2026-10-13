from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class LegalSourceBase(BaseModel):
    source_url: Optional[str] = None
    resolved_url: Optional[str] = None
    source_name: str
    source_type: str = "OFFICIAL_WEB"  # OFFICIAL_WEB, DIRECT_PDF, BUNDLED, MANUAL_UPLOAD
    source_verification_status: str = "UNVERIFIED"  # VERIFIED, UNVERIFIED, FLAGGED, OFFICIAL_DOMAIN
    document_title: str
    jurisdiction: str
    document_type: str
    publication_date: Optional[str] = None
    effective_date: Optional[str] = None


class LegalSourceResponse(LegalSourceBase):
    id: int
    content_hash: str
    local_document_ref: Optional[str] = None
    repository_id: Optional[int] = None
    version: int
    previous_version_id: Optional[int] = None
    processing_status: str
    legal_review_status: str
    indexing_status: str = "NOT_INDEXED"
    error_message: Optional[str] = None
    page_count: Optional[int] = 0
    chunk_count: Optional[int] = 0
    chroma_doc_id: Optional[int] = None
    is_active: bool
    can_view_document: bool = False
    can_open_source: bool = False
    http_status: Optional[int] = None
    failure_category: Optional[str] = None
    download_attempts: Optional[int] = 1
    last_attempted_at: Optional[datetime] = None
    alternative_source_url: Optional[str] = None
    gazette_notification_number: Optional[str] = None
    issuing_authority: Optional[str] = None
    upload_reason: Optional[str] = None
    retrieval_date: datetime
    reviewed_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class DiscoverRequest(BaseModel):
    source_ids: Optional[List[str]] = None


class RejectActionRequest(BaseModel):
    reason: Optional[str] = None


class ReconcileResponse(BaseModel):
    total_sources: int
    active_sources: int
    verified_in_chroma: int
    missing_in_chroma: int
    indexing_failed: int
    details: List[dict]


class CoverageOverviewResponse(BaseModel):
    total_requirements: int
    covered_count: int
    pending_review_count: int
    download_failed_count: int
    missing_gaps_count: int
    coverage_percentage: float
    topics: dict
