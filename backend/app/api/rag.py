"""
app/api/rag.py

API route exposing the Retrieval-Augmented Generation (RAG) pipeline.

This module contains no RAG logic itself - it only validates the
request/response shape and delegates entirely to
app.services.rag_service.answer_question().
"""

import logging

from fastapi import APIRouter, HTTPException, status

from app.schemas.rag import RAGRequest, RAGResponse
from app.services.rag_service import answer_question

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/rag", tags=["RAG"])


@router.post("/ask", response_model=RAGResponse, status_code=status.HTTP_200_OK)
def ask(request: RAGRequest) -> RAGResponse:
    """
    Answer a question using the RAG pipeline.

    Delegates entirely to app.services.rag_service.answer_question(),
    which embeds the question, retrieves relevant contract chunks, and
    generates a grounded answer.

    Args:
        request: RAGRequest containing the user's question.

    Returns:
        RAGResponse containing the generated answer and the source chunks
        used to produce it.

    Raises:
        HTTPException: 500 if answer_question() raises a RuntimeError.
    """
    logger.info("Received /rag/ask request: question=%r", request.question)

    try:
        result = answer_question(
        question=request.question,
        document_id=request.document_id,
        )
    except RuntimeError:
        logger.exception("answer_question failed for question=%r", request.question)
        raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Failed to generate an answer.",
        )

    logger.info("Successfully answered question=%r", request.question)

    return RAGResponse(
        answer=result["answer"],
        sources=result["sources"],
    )