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
    r"my remuneration|my bonus|my equity|my shares|my vesting|"
    r"probation|probation period|notice period|salary|leave|holiday|termination)\b",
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

def _find_matching_compliance_finding(question: str, history: List[Message]) -> Optional[dict]:
    findings = []
    for msg in reversed(history):
        if msg.role == MessageRole.ASSISTANT and msg.response_metadata and msg.response_metadata.get("type") == "compliance_report":
            findings = msg.response_metadata.get("findings", [])
            break
    if not findings:
        return None

    q_lower = question.lower()
    
    # 1. Topic name match
    for finding in findings:
        topic = finding.get("topic", "").lower()
        if topic in q_lower:
            return finding
            
        stop_words = {"and", "or", "the", "a", "of", "in", "to", "for"}
        topic_words = [w for w in topic.split() if w not in stop_words]
        if len(topic_words) > 0 and all(w in q_lower for w in topic_words):
            return finding
            
        if "notice period" in topic and "notice period" in q_lower:
            return finding
        if "suspension" in topic and "suspension" in q_lower:
            return finding
        if "deduction" in topic and "deduction" in q_lower:
            return finding
        if "gratuity" in topic and "gratuity" in q_lower:
            return finding
        if "maternity" in topic and "maternity" in q_lower:
            return finding
        if "overtime" in topic and "overtime" in q_lower:
            return finding

    # 2. Status match (if exact reference)
    statuses_in_q = []
    if "non-compliant" in q_lower or "non compliant" in q_lower or "noncompliant" in q_lower:
        statuses_in_q.append("POTENTIALLY_NON_COMPLIANT")
    elif "compliant" in q_lower:
        statuses_in_q.append("COMPLIANT")
    if "missing" in q_lower:
        statuses_in_q.append("POTENTIALLY_MISSING")
    if "insufficient" in q_lower:
        statuses_in_q.append("INSUFFICIENT_EVIDENCE")

    if statuses_in_q:
        for status in statuses_in_q:
            matching_findings = [f for f in findings if f.get("status") == status]
            if len(matching_findings) == 1:
                return matching_findings[0]

    return None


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
    active_documents: List[Document],
    preferred_language: str = "en",
) -> AIResult:
    """
    Decide how to answer `question` and return the result.

    Args:
        question: the user's latest message.
        history: prior Message rows for this chat (oldest first),
            excluding the message just saved for `question`.
        active_documents: the ACTIVE Documents attached to this chat.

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

    # FAST PATH: If the question explicitly contains legal/contract/compliance keywords,
    # bypass the slow LLM-based domain guard to improve response latency.
    is_obviously_legal = (
        _is_document_question(question) or 
        _is_compliance_question(question) or 
        _is_labour_law_question(question)
    )
    
    compliance_finding = _find_matching_compliance_finding(question, history)
    if compliance_finding:
        logger.info("Found matching compliance finding for question: %s", compliance_finding.get("topic"))
        is_obviously_legal = True
    
    if not is_obviously_legal and not is_legal_domain(question, history):
        logger.info("Domain Guard blocked request: %s", question)
        return {
            "answer": "I'm Legal AI, designed to assist with legal, labour-law, employment, contract, and compliance-related matters. I can't assist with unrelated general-purpose requests.",
            "sources": [],
            "mode": "general"
        }

    if not active_documents:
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
    if compliance_finding:
        selected_mode = "hybrid"
    elif not selected_mode:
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

    document_ids = [doc.id for doc in active_documents]

    if selected_mode == "hybrid":
        logger.info(
            "Hybrid mode selected (document_ids=%s).",
            document_ids,
        )

        try:
            hybrid_result = answer_hybrid_question(
                question=question,
                document_ids=document_ids,
                history=history,
                preferred_language=preferred_language,
                compliance_finding=compliance_finding,
            )
        except Exception as e:
            logger.exception(
                "Hybrid RAG generation failed for document_ids=%s",
                document_ids,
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
            "Document mode selected (document_ids=%s).",
            document_ids,
        )

        try:
            knowledge_result = retrieve_contract_context(
                question=question,
                document_ids=document_ids,
                history=history,
                preferred_language=preferred_language,
            )
        except Exception as e:
            logger.exception(
                "Document-mode RAG generation failed for document_ids=%s",
                document_ids,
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