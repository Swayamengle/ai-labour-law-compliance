"""
Pydantic schemas for Chat <-> Document attachment endpoints.

Deliberately lightweight and attachment-specific -- does NOT reuse
app.schemas.document.DocumentResponse, since that carries upload
metadata (file_path, file_size, content_type, etc.) the attachment
endpoints don't need to expose.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field 

from app.models.chat_document import ChatDocumentStatus


class AttachDocumentRequest(BaseModel):
    document_id: int = Field(..., gt=0)


class ChatDocumentNestedDocument(BaseModel):
    id: int
    original_filename: str
    extraction_status: str
    extraction_progress: int = 0
    created_at: datetime = Field(validation_alias="uploaded_at", serialization_alias="created_at", default=None)

    model_config = ConfigDict(from_attributes=True)


class ChatDocumentResponse(BaseModel):
    chat_id: int
    document_id: int
    filename: str
    status: ChatDocumentStatus
    attached_at: datetime
    removed_at: Optional[datetime] = None
    document: ChatDocumentNestedDocument

    model_config = ConfigDict(from_attributes=True)


class DetachDocumentResponse(BaseModel):
    message: str
    chat_id: int
    document_id: int