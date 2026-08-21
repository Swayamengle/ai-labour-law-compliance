"""
Pydantic schemas for the Message-sending endpoint
(POST /chats/{chat_id}/messages).

Kept separate from app/schemas/chat.py since Chat and Message are
distinct resources.
"""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SendMessageRequest(BaseModel):
    message: str = Field(
        ...,
        min_length=1,
        max_length=4000,
    )

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("message must not be blank")
        return stripped


class CitationResponse(BaseModel):
    """
    Mirrors the chunk/source shape already produced by the existing
    vector_store_service / rag_service (filename, chunk position,
    similarity distance, and a text excerpt).
    """

    id: int
    source_type: Optional[str] = None
    chunk_id: Optional[str] = None
    filename: str
    chunk_number: Optional[int] = None
    total_chunks: Optional[int] = None
    distance: Optional[float] = None
    text: Optional[str] = None
    metadata: Optional[dict] = Field(default_factory=dict)

    model_config = ConfigDict(from_attributes=True)


class SendMessageResponse(BaseModel):
    message_id: int
    chat_id: int
    content: str
    mode: Literal["general", "document", "hybrid", "labour_law"]
    sources: list[CitationResponse] = Field(default_factory=list)
    created_at: datetime
    last_message_at: datetime


class ComplianceReportResponse(BaseModel):
    """
    Dedicated response schema for the compliance report generation endpoint.
    Separates the 'pdf_export' mode from standard AI conversation modes.
    """
    message_id: int
    chat_id: int
    content: str
    mode: Literal["pdf_export"]
    sources: list[CitationResponse] = Field(default_factory=list)
    created_at: datetime
    last_message_at: datetime