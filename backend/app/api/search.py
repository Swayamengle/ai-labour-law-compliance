"""
app/api/search.py

API route for semantic search over embedded employment contract chunks.

Flow:
    SearchRequest.query
        -> generate_query_embedding()   (app.services.query_service)
        -> search_similar_chunks()      (app.services.vector_store_service)
        -> list[SearchResult]
"""

import logging
from typing import List

from fastapi import APIRouter, HTTPException, status

from app.schemas.search import SearchRequest, SearchResult
from app.services.query_service import generate_query_embedding
from app.services.vector_store_service import search_similar_chunks

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/search", tags=["Search"])


@router.post("/", response_model=List[SearchResult])
def search(request: SearchRequest) -> List[SearchResult]:
    """
    Perform a semantic similarity search over stored contract chunks.

    Embeds the incoming query string, searches the vector store for the
    most similar chunks, and returns them as a list of SearchResult.

    Args:
        request: SearchRequest containing the raw query string.

    Returns:
        A list of SearchResult objects ordered from most to least similar.
        Returns an empty list if no matches are found.

    Raises:
        HTTPException: 500 if embedding generation or the vector store
            search fails.
    """
    if not request.query.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Query cannot be empty."
        )
    logger.info("Received search request: query=%r", request.query)

    try:
        query_embedding = generate_query_embedding(request.query)
    except Exception:
        logger.exception("Failed to generate query embedding for query=%r", request.query)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate query embedding.",
        )

    try:
        raw_results = search_similar_chunks(query_embedding=query_embedding, top_k=5)
    except Exception:
        logger.exception("Vector store search failed for query=%r", request.query)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to search the vector store.",
        )

    results = [
        SearchResult(
            text=item["text"],
            distance=item["distance"],
            metadata=item["metadata"],
        )
        for item in raw_results
    ]

    logger.info("Search for query=%r returned %d result(s).", request.query, len(results))

    return results