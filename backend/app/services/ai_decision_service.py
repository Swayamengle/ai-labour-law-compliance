"""
ai_decision_service.py

This module is the seam described in the architecture review: the
single place that decides which knowledge source(s) answer a given
question. Today the "decision" is a hardcoded rule (no active
document -> general Indian labour-law knowledge via Gemini directly;
one active document -> the existing knowledge_service pipeline,
unchanged).

When the Labour Law Knowledge Base and hybrid retrieval are built,
only this file changes. Its public function signature and return
shape stay stable, so conversation_service, the API layer, and the
frontend contract never need to change.

DO NOT duplicate OCR / chunking / embedding / vector-store logic here
-- this module only orchestrates existing services (knowledge_service,
gemini_service) and never talks to ChromaDB or Gemini's SDK directly
except through generate_answer.
"""

import logging

from typing import List, Literal, Optional, TypedDict

from app.models.document import Document
from app.models.message import Message, MessageRole
from app.prompts.general_assistant import GENERAL_LABOUR_LAW_SYSTEM_PROMPT
from app.services.gemini_service import generate_answer
from app.services.knowledge_service import retrieve_contract_context

logger = logging.getLogger(__name__)


class AIResult(TypedDict):
    """
    Standard response returned by the AI decision layer,
    regardless of which answering strategy is used.
    """

    answer: str
    sources: list[dict]
    mode: Literal["general", "document", "hybrid"]

MAX_HISTORY_MESSAGES = 20


def _format_history(history: List[Message]) -> str:
    """
    Render prior messages as a simple alternating transcript. Kept as
    its own function so it can later be swapped for a token-budgeted
    or summarized version (roadmap: Conversation Memory) without
    touching the rest of this module.
    """
    if not history:
        return "(no prior conversation)"

    lines = []
    for msg in history[-MAX_HISTORY_MESSAGES:]:
        if msg.role == MessageRole.USER:
            speaker = "User"
        elif msg.role == MessageRole.ASSISTANT:
            speaker = "Assistant"
        else:
            speaker = "System"
        lines.append(f"{speaker}: {msg.content}")

    return "\n".join(lines)


def _build_general_prompt(question: str, history: List[Message]) -> str:
    history_block = _format_history(history)

    return (
        f"{GENERAL_LABOUR_LAW_SYSTEM_PROMPT}\n"
        f"Conversation so far:\n{history_block}\n\n"
        f"User's new question:\n{question}\n\n"
        f"Answer:"
    )


def resolve_answer(
    question: str,
    history: List[Message],
    active_document: Optional[Document],
) -> AIResult:
    """
    Decide how to answer `question` and return the result.

    Args:
        question: the user's latest message.
        history: prior Message rows for this chat (oldest first),
            excluding the message just saved for `question`.
        active_document: the single ACTIVE Document attached to this
            chat, if any (per the v1 one-active-document constraint).

    Returns:
        {
            "answer": str,
            "sources": list[dict],   # empty for general mode
            "mode": "general" | "document",
        }

    Raises:
        RuntimeError: on unexpected failures from the underlying
            gemini_service / knowledge_service calls (propagated so
            the caller can decide how to surface a 502).
            # Current routing strategy:
            # - No active document -> General Indian Labour Law assistant
            # - Active document -> Existing knowledge_service pipeline
            #
            # Future versions may also route to:
            # - Labour Law Knowledge Base
            # - Hybrid retrieval
    """
    if active_document is None:
        logger.info(
            "General mode selected (question_length=%d).",
            len(question),
        )
        prompt = _build_general_prompt(question, history)

        try:
            answer = generate_answer(prompt)
        except Exception:
            logger.exception("General-mode Gemini generation failed.")
            raise RuntimeError("Failed to generate a general-knowledge answer.") from e

        return {"answer": answer, "sources": [], "mode": "general"}

    logger.info(
        "Document mode selected (document_id=%s, filename=%s).",
        active_document.id,
        active_document.filename,
    )

    try:
        knowledge_result = retrieve_contract_context(
            question=question,
            document_id=active_document.id,
    )
    except Exception as e:
        logger.exception(
            "Document-mode RAG generation failed for document_id=%s",
            active_document.id,
        )
        raise RuntimeError("Failed to generate a document-grounded answer.") from e

    return {
        "answer": knowledge_result["answer"],
        "sources": knowledge_result["sources"],
        "mode": "document",
    }