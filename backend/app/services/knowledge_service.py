"""
knowledge_service.py

Architectural seam between ai_decision_service and the underlying
knowledge sources. Today there is only one knowledge source
(uploaded employment contracts, served via rag_service), so this
module is intentionally a thin delegation layer.

The purpose of this seam is NOT to add behaviour -- it exists so
ai_decision_service depends on "the knowledge layer" rather than on
rag_service directly, keeping the door open for future knowledge
sources without requiring ai_decision_service to change again.

This module does NOT:
    - implement any retrieval logic itself
    - transform, filter, or reshape data returned by rag_service
    - log retrieval activity (rag_service already owns that logging)

Future milestones (NOT IMPLEMENTED TODAY):
    - retrieve_labour_context(...)   -> Labour Law Knowledge Base retrieval
    - retrieve_hybrid_context(...)   -> combined contract + labour-law retrieval
"""

from typing import Any, List
from app.models.message import Message

from app.services.rag_service import answer_question


def retrieve_contract_context(
    question: str,
    document_ids: List[int],
    history: List[Message] = None,
    preferred_language: str = "en",
) -> dict[str, Any]:
    """
    Retrieve a grounded answer from the uploaded-contract knowledge
    source. Delegates directly to rag_service.answer_question with
    no additional logic -- a pure pass-through.

    Args:
        question: The user's natural-language question. Must be a
            non-empty string.
        document_ids: List of IDs of the documents to search.
        history: Optional list of previous conversation messages.

    Returns:
        The dict returned by rag_service.answer_question, unchanged:
            {
                "answer": str,
                "sources": list,
            }

    Raises:
        ValueError: Propagated unchanged from rag_service.answer_question.
        RuntimeError: Propagated unchanged from rag_service.answer_question.
    """
    return answer_question(question=question, document_ids=document_ids, history=history, preferred_language=preferred_language)


# TODO(future milestone - Labour Law Knowledge Base):
#     def retrieve_labour_context(...) -> Dict[str, Any]:
#         Retrieve context from the general labour-law knowledge base
#         (not tied to a specific uploaded document).

# TODO(future milestone - Hybrid Retrieval):
#     def retrieve_hybrid_context(...) -> Dict[str, Any]:
#         Combine contract-specific and labour-law-KB retrieval into
#         a single context for compliance-checking use cases.