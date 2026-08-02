"""
rag_service.py

Orchestration layer for the Retrieval-Augmented Generation (RAG)
pipeline. Ties together query embedding, vector-store retrieval, and
Gemini-based answer generation into a single call.

Flow:
    question
        -> generate_query_embedding()   (app.services.query_service)
        -> search_similar_chunks()      (app.services.vector_store_service)
        -> build prompt from retrieved chunks
        -> generate_answer()            (app.services.gemini_service)
        -> {"answer": ..., "sources": ...}

This module does NOT:
    - define any API routes
    - generate embeddings itself (delegates to query_service)
    - call ChromaDB directly (delegates to vector_store_service)
"""

import logging
from typing import Any, Dict, List

from app.services.gemini_service import generate_answer
from app.services.query_service import generate_query_embedding
from app.services.vector_store_service import search_similar_chunks

logger = logging.getLogger(__name__)

TOP_K = 3

NO_MATCHES_RESPONSE: Dict[str, Any] = {
    "answer": "I couldn't find any relevant information in the uploaded documents.",
    "sources": [],
}

_PROMPT_TEMPLATE = """You are an AI Employment Law Assistant specializing in Indian employment contracts.

Use ONLY the provided context to answer the question.

Rules:
- Do not use outside knowledge.
- Do not make assumptions.
- If the answer is not explicitly present in the context, reply exactly:
"I couldn't find this information in the uploaded documents."
- Answer clearly and concisely.
- If applicable, quote relevant clauses from the context.

Context:
{context}

Question:
{question}

Answer:"""


def _build_prompt(question: str, chunks: List[Dict[str, Any]]) -> str:
    """
    Build the RAG prompt from the retrieved chunks and the user's
    question, following the required template.

    Args:
        question: The user's question.
        chunks: Raw search results from search_similar_chunks(), each
            expected to contain a "text" key.

    Returns:
        The fully assembled prompt string.
    """
    context = "\n\n".join(chunk["text"] for chunk in chunks)
    return _PROMPT_TEMPLATE.format(context=context, question=question)


def answer_question(question: str) -> Dict[str, Any]:
    """
    Answer a user's question using the full RAG pipeline: embed the
    question, retrieve the most relevant contract chunks, and generate a
    grounded answer via Gemini.

    Args:
        question: The user's natural-language question. Must be a
            non-empty string.

    Returns:
        A dict of the form:
            {
                "answer": str,
                "sources": list,
            }
        If no relevant chunks are found in the vector store, "answer" is
        a fixed fallback message and "sources" is an empty list.
        Otherwise, "sources" contains the raw search results returned by
        search_similar_chunks() (text, distance, and metadata per chunk).

    Raises:
        ValueError: If `question` is empty or not a string.
        RuntimeError: If any unexpected failure occurs during embedding
            generation, retrieval, or answer generation. Errors already
            raised as RuntimeError by the underlying services propagate
            unchanged; other unexpected exceptions are wrapped in a
            RuntimeError for a consistent error contract.
    """
    if not isinstance(question, str) or not question.strip():
        raise ValueError("question must be a non-empty string.")
    question = question.strip()

    logger.info("Answering question: %r", question)

    # Step 1: embed the question.
    try:
        query_embedding = generate_query_embedding(question)
    except RuntimeError:
        raise
    except Exception as e:
        logger.exception("Unexpected failure generating query embedding.")
        raise RuntimeError("Unexpected failure generating query embedding.") from e

    # Step 2: retrieve similar chunks.
    try:
        search_results = search_similar_chunks(query_embedding=query_embedding, top_k=TOP_K)
    except RuntimeError:
        raise
    except Exception as e:
        logger.exception("Unexpected failure searching the vector store.")
        raise RuntimeError("Unexpected failure searching the vector store.") from e

    if not search_results:
        logger.info("No relevant chunks found for question: %r", question)
        return dict(NO_MATCHES_RESPONSE)

    logger.info(
        "Retrieved %d chunk(s) for question: %r", len(search_results), question
    )

    # Step 3: build the prompt and generate the answer.
    prompt = _build_prompt(question, search_results)

    try:
        answer = generate_answer(prompt)
    except RuntimeError:
        raise
    except Exception as e:
        logger.exception("Unexpected failure generating answer via Gemini.")
        raise RuntimeError("Unexpected failure generating answer via Gemini.") from e

    logger.info("Successfully generated answer for question: %r", question)

    return {"answer": answer, "sources": search_results}