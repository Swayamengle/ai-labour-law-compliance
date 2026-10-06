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
import re

from typing import List, Literal, Optional, TypedDict

from app.models.document import Document
from app.models.message import Message, MessageRole
from app.prompts.general_assistant import GENERAL_LABOUR_LAW_SYSTEM_PROMPT
from app.services.gemini_service import generate_answer
from app.services.knowledge_service import retrieve_contract_context
from app.services.rag_service import answer_hybrid_question, answer_labour_law_question
from app.services.domain_guard import is_legal_domain

logger = logging.getLogger(__name__)


class AIResult(TypedDict):
    """
    Standard response returned by the AI decision layer,
    regardless of which answering strategy is used.
    """

    answer: str
    sources: list[dict]
    mode: Literal["general", "document", "hybrid", "labour_law", "pdf_export"]
    # Optional metadata that will be saved in Message.response_metadata
    response_metadata: Optional[dict]

MAX_HISTORY_MESSAGES = 20

# Lightweight, deliberately simple signal for "this question is asking
# to compare the user's document against the law" rather than a purely
# document-specific question. NOT an AI classifier - a keyword heuristic
# is intentional for this step (see Change 3 discussion): it only needs
# to distinguish "what does my contract say" from "is what my contract
# says legal", and false negatives just fall back to the existing,
# already-working document mode rather than failing anything.
#
# Word-boundary patterns (\b) are used for short/common words like
# "law" and "act" specifically to avoid matching inside unrelated words
# such as "contract" or "lawyer".
_COMPLIANCE_SIGNAL_PATTERN = re.compile(
    r"\b(compliant|compliance|comply|illegal|legal|legally|violat|permissible|as per law|under the law)\b",
    re.IGNORECASE,
)

_PDF_EXPORT_SIGNAL_PATTERN = re.compile(
    r"\b(pdf|export|download)\b",
    re.IGNORECASE,
)

_DOCUMENT_SIGNAL_PATTERN = re.compile(
    r"\b(contract|agreement|document|file|pdf|offer letter|appointment letter|onboarding|"
    r"my salary|my notice|my probation|my leave|my holiday|my termination|"
    r"my employer|my company|my hours|my wages|my deduction|my deductions|my pay|"
    r"my remuneration|my bonus|my equity|my shares|my vesting)\b",
    re.IGNORECASE,
)

_LABOUR_LAW_SIGNAL_PATTERN = re.compile(
    r"\b(law|laws|statute|statutory|act|code on wages|minimum wage|maternity|leave|wage|wages|"
    r"gratuity|pf|provident fund|bonus|deduction|deductions|employee|employer|working hours|"
    r"shift|workplace|compensation|overtime|retrenchment|labour|labor|employment)\b",
    re.IGNORECASE,
)

def _is_document_question(question: str) -> bool:
    return bool(_DOCUMENT_SIGNAL_PATTERN.search(question))

def _is_compliance_question(question: str) -> bool:
    return bool(_COMPLIANCE_SIGNAL_PATTERN.search(question))

def _is_labour_law_question(question: str) -> bool:
    return bool(_LABOUR_LAW_SIGNAL_PATTERN.search(question))

def _is_contextual_followup(question: str) -> bool:
    followup_pattern = re.compile(
        r"\b(this|that|these|those|it|they|second clause|first clause|previous|above|same|what about|how about)\b",
        re.IGNORECASE
    )
    return bool(followup_pattern.search(question))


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
    preferred_language: str = "en",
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
    # (Removed auto-trigger PDF export logic to make it deterministic via UI)

    if not is_legal_domain(question, history):
        logger.info("Domain Guard blocked request: %s", question)
        return {
            "answer": "I'm Legal AI, designed to assist with legal, labour-law, employment, contract, and compliance-related matters. I can't assist with unrelated general-purpose requests.",
            "sources": [],
            "mode": "general"
        }

    if active_document is None:
        logger.info(
            "General mode selected (question_length=%d).",
            len(question),
        )
        prompt = _build_general_prompt(question, history)
        
        from app.services.rag_service import append_language_instruction
        prompt = append_language_instruction(prompt, preferred_language)

        try:
            answer = generate_answer(prompt)
        except Exception as e:
            logger.exception("General-mode Gemini generation failed.")
            raise RuntimeError("Failed to generate a general-knowledge answer.") from e

        return {"answer": answer, "sources": [], "mode": "general"}

    selected_mode = None

    # 1. Contextual follow-up stickiness
    if history and _is_contextual_followup(question):
        last_assistant_message = next((m for m in reversed(history) if m.role == MessageRole.ASSISTANT), None)
        if last_assistant_message and last_assistant_message.response_metadata:
            prev_mode = last_assistant_message.response_metadata.get("mode")
            if prev_mode in ("hybrid", "document", "general"):
                selected_mode = prev_mode

    # 2. Intent Classification based on user's conceptual mapping
    if not selected_mode:
        is_contract = _is_document_question(question)
        is_comp = _is_compliance_question(question)
        is_law = _is_labour_law_question(question)

        if is_contract and is_comp:
            selected_mode = "hybrid"
        elif is_contract:
            selected_mode = "document"
        elif is_law or is_comp:
            selected_mode = "labour_law"
        else:
            selected_mode = "general"

    if selected_mode == "labour_law":
        try:
            logger.info("Labour law mode selected. Checking labour-law knowledge base...")
            ll_result = answer_labour_law_question(question, preferred_language=preferred_language)
            if ll_result["answer"] is not None:
                return {
                    "answer": ll_result["answer"],
                    "sources": ll_result["sources"],
                    "mode": "labour_law"
                }
            else:
                # Fallback to general if vector db returns 0 statutory chunks
                logger.info("No statutory chunks found, falling back to general mode.")
                selected_mode = "general"
        except Exception as e:
            logger.warning("Labour law check failed: %s. Falling back to general.", e)
            selected_mode = "general"

    if selected_mode == "hybrid":
        logger.info(
            "Hybrid mode selected (document_id=%s, filename=%s).",
            active_document.id,
            active_document.filename,
        )

        try:
            hybrid_result = answer_hybrid_question(
                question=question,
                document_id=active_document.id,
                history=history,
                preferred_language=preferred_language,
            )
        except Exception as e:
            logger.exception(
                "Hybrid RAG generation failed for document_id=%s",
                active_document.id,
            )
            raise RuntimeError(
                "Failed to generate a hybrid compliance answer."
            ) from e

        return {
            "answer": hybrid_result["answer"],
            "sources": hybrid_result["sources"],
            "mode": "hybrid",
        }

    elif selected_mode == "document":
        logger.info(
            "Document mode selected (document_id=%s, filename=%s).",
            active_document.id,
            active_document.filename,
        )

        try:
            knowledge_result = retrieve_contract_context(
                question=question,
                document_id=active_document.id,
                history=history,
                preferred_language=preferred_language,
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

    else:
        logger.info("General mode selected (fallback for unrelated question).")
        prompt = _build_general_prompt(question, history)

        from app.services.rag_service import append_language_instruction
        prompt = append_language_instruction(prompt, preferred_language)

        try:
            answer = generate_answer(prompt)
        except Exception as e:
            logger.exception("General-mode Gemini generation failed.")
            raise RuntimeError("Failed to generate a general-knowledge answer.") from e

        return {"answer": answer, "sources": [], "mode": "general"}