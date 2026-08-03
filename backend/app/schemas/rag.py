"""
Pydantic schemas for the RAG API.
"""

from typing import Any, Dict, List

from pydantic import BaseModel, Field


class RAGRequest(BaseModel):
    """Request body for asking a question."""

    question: str = Field(
        ...,
        description="The user's natural-language question.",
    )

    document_id: int = Field(
        ...,
        description="The document to search.",
    )


class RAGResponse(BaseModel):
    """Response returned by the RAG pipeline."""

    answer: str = Field(
        ...,
        description="The AI-generated answer.",
    )

    sources: List[Dict[str, Any]] = Field(
        ...,
        description="Retrieved chunks used as context.",
    )