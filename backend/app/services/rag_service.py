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
from typing import Any, Dict, List, Optional

from app.models.message import Message, MessageRole

def append_language_instruction(prompt: str, preferred_language: str) -> str:
    if not preferred_language or preferred_language == "en":
        return prompt
        
    instructions = {
        "hi": "Hindi",
        "mr": "Marathi",
        "gu": "Gujarati",
        "bn": "Bengali",
        "ta": "Tamil",
        "te": "Telugu",
        "kn": "Kannada",
        "ml": "Malayalam",
        "pa": "Punjabi"
    }
    lang_name = instructions.get(preferred_language)
    if not lang_name:
        return prompt
        
    instruction = (
        f"\n\nIMPORTANT LANGUAGE INSTRUCTION:\n"
        f"Respond to the user in {lang_name}. "
        f"Preserve official Indian legislation names, Act names, section numbers, "
        f"and important legal terminology accurately. Explain the meaning naturally in {lang_name}."
    )
    return prompt + instruction
from app.services.gemini_service import generate_answer
from app.services.query_service import generate_query_embedding
from app.services.vector_store_service import search_collection_chunks, search_similar_chunks

logger = logging.getLogger(__name__)

TOP_K = 20

NO_MATCHES_RESPONSE: Dict[str, Any] = {
    "answer": "I couldn't find any relevant information in the uploaded documents.",
    "sources": [],
}

# Developer-owned collection populated by
# app.services.labour_law_ingest_service. Kept local to this module,
# same convention as vector_store_service.py's own
# LABOUR_LAW_COLLECTION_NAME.
LABOUR_LAW_COLLECTION_NAME = "labour_laws"

# Mirrors TOP_K for the document-RAG path; kept separate so the two
# retrieval paths can be tuned independently later without touching
# each other. Matches the top_k already exercised when Change 1 was
# tested against the labour_laws collection.
LABOUR_LAW_TOP_K = 15

LABOUR_LAW_NO_MATCHES_RESPONSE: Dict[str, Any] = {
    "answer": "I couldn't find this in the labour-law knowledge base.",
    "sources": [],
}

_PROMPT_TEMPLATE = """
You are a helpful AI Legal Assistant.

Rules:
1. START DIRECTLY WITH THE ANSWER using the retrieved contract evidence. Do not introduce yourself (e.g. "I am Legal AI...") or explain your scope.
2. Answer using the supplied user document context if it contains the relevant information.
3. If the user document context is empty or does NOT contain the answer, state explicitly: "Your uploaded document does not contain enough information to answer this." Then, provide a general, helpful answer based on your knowledge.
4. Clearly distinguish between what is in the document and what is general knowledge.
5. You MUST cite your sources by appending the exact [Citation ID] in brackets at the end of every sentence that relies on it. (e.g., The deduction is valid [2].)
6. Never invent a Citation ID. Only use IDs provided in the context.
7. Quote important clauses whenever possible.
8. If multiple chunks support the answer, combine them.
9. Keep the answer concise and professional.
10. Conversation history provides conversational context only. Legal facts must come from the retrieved context. Never treat previous assistant statements as authoritative legal evidence.
11. FORMATTING RULE FOR LEGAL SOURCES: When the response contains a distinct legal provision, act, or official source that is important to the answer, format it as a compact bullet point.
    Format EXACTLY like this:
    - **[Legal Source Name]** — [concise explanation of what that source says]. **[Citation ID]**
    Provide a direct explanation first, then list the legal sources. Do NOT create separate headings like "Relevant Law". Do NOT turn ordinary conversational answers into bullets unnecessarily.

CONVERSATION HISTORY:
{history_block}

USER DOCUMENT CONTEXT:
{context}

Question:
{question}

Answer:
"""

_LABOUR_LAW_PROMPT_TEMPLATE = """
You are a helpful AI Legal Assistant specializing in Indian labour law.

The context below is drawn ONLY from the developer-maintained Indian
labour-law knowledge base (statutes and related legal source PDFs). It
is NOT a user-uploaded document.

Rules:
1. START DIRECTLY WITH THE ANSWER. Do not introduce yourself or explain your scope.
2. Answer using the supplied legal context if it contains the relevant information.
3. If the retrieved context is insufficient to answer the question or the context is empty, state explicitly: "The labour-law knowledge base does not contain enough information to answer this." Then, provide a general, helpful answer based on your knowledge.
4. Clearly distinguish what the legal source actually states from any general observation or assumption.
5. You MUST cite your sources by appending the exact [Citation ID] in brackets at the end of every sentence that relies on it. (e.g., The deduction is valid [2].)
6. Never invent a Citation ID. Only use IDs provided in the context.
7. Quote important statutory language whenever possible.
8. If multiple chunks support the answer, combine them.
9. Keep the answer concise and professional.
10. Never invent legal provisions, section numbers, or figures.
11. FORMATTING RULE FOR LEGAL SOURCES: When the response contains a distinct legal provision, act, or official source that is important to the answer, format it as a compact bullet point.
    Format EXACTLY like this:
    - **[Legal Source Name]** — [concise explanation of what that source says]. **[Citation ID]**
    Provide a direct explanation first, then list the legal sources. Do NOT create separate headings like "Relevant Law". Do NOT turn ordinary conversational answers into bullets unnecessarily.

Legal Context:
{context}

Question:
{question}

Answer:
"""



def _validate_citations(answer: str, valid_ids: set) -> str:
    import re
    def replacer(match):
        try:
            cid = int(match.group(1))
            if cid in valid_ids:
                return match.group(0)
        except ValueError:
            pass
        return ""
    return re.sub(r'\[(\d+)\]', replacer, answer)

def _format_history_for_prompt(history: Optional[List[Message]]) -> str:
    if not history:
        return "(no prior conversation)"
    lines = []
    for msg in history:
        speaker = "User" if msg.role == MessageRole.USER else "Assistant"
        lines.append(f"{speaker}: {msg.content}")
    return "\n".join(lines)


def _rewrite_query(question: str, history: Optional[List[Message]]) -> str:
    """
    Rewrite the user's question into a standalone search query using the
    conversation history (if any), AND expand it with relevant legal
    synonyms and contract terminology to improve dense vector retrieval.
    If rewriting fails, gracefully fall back to the original question.
    """
    if not history:
        # Optimization: no history means no context to resolve, skip LLM expansion to reduce latency
        return question
        
    import re
    followup_pattern = re.compile(
        r"\b(this|that|these|those|it|they|second clause|first clause|previous|above|same|what about|how about)\b",
        re.IGNORECASE
    )
    if not followup_pattern.search(question):
        # Optimization: If the question does not contain follow-up references, 
        # assume it's standalone and skip LLM query expansion to improve latency.
        return question

    history_block = _format_history_for_prompt(history)
    
    rewrite_prompt = (
        "You are a retrieval-query expansion component, not a legal answer generator. "
        "Given the following conversation history (if any) and the user's latest question, "
        "rewrite the latest question into a concise, standalone search query. "
        "Your goal is to improve semantic retrieval by converting colloquial wording into "
        "formal/legal terminology and appending closely related legal synonyms.\n\n"
        "Rules:\n"
        "1. Only produce the search query. Do not answer the question or provide explanations.\n"
        "2. Add relevant synonyms and related terminology (e.g., 'deduct money' -> 'deductions, withholdings, recovery of amounts owed').\n"
        "3. DO NOT invent facts, specific contract clauses, percentages (e.g., 50%), dates, or legal conclusions.\n"
        "4. DO NOT assume a deduction is for absence, damage, loan, or advance unless explicitly stated in the input.\n"
        "5. Keep the expanded query short and compact. Do not output a paragraph.\n"
        "6. If history exists, resolve pronouns like 'that' or 'it'.\n\n"
        f"Conversation History:\n{history_block}\n\n"
        f"Latest Question:\n{question}\n\n"
        "Expanded Standalone Search Query:"
    )

    try:
        rewritten = generate_answer(rewrite_prompt)
        if rewritten and rewritten.strip():
            logger.info("Rewrote query from %r to %r", question, rewritten.strip())
            return rewritten.strip()
    except Exception:
        logger.warning("Query rewriting failed. Falling back to original question.")

    return question


def _build_prompt(question: str, chunks: List[Dict[str, Any]], history: Optional[List[Message]] = None) -> str:
    """
    Build the RAG prompt from the retrieved chunks and the user's
    question, following the required template.

    Args:
    question: The user's natural-language question. Must be a
        non-empty string.
    document_id: ID of the document to search.

    Returns:
        The fully assembled prompt string.
    """
    history_block = _format_history_for_prompt(history)
    context = "\n\n".join(
        f"""[Source]
    Citation ID: {chunk["id"]}
    Filename: {chunk["filename"]}
    Chunk: {chunk["chunk_number"]}/{chunk["total_chunks"]}

    {chunk["text"][:500]}"""
        for chunk in chunks
    )
    return _PROMPT_TEMPLATE.format(context=context, question=question, history_block=history_block)


def answer_question(question: str, document_ids: List[int], history: Optional[List[Message]] = None, preferred_language: str = "en") -> Dict[str, Any]:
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

    # Step 1: rewrite query (if history exists) and embed it.
    rewritten_query = _rewrite_query(question, history)
    try:
        query_embedding = generate_query_embedding(rewritten_query)
    except RuntimeError:
        raise
    except Exception as e:
        logger.exception("Unexpected failure generating query embedding.")
        raise RuntimeError("Unexpected failure generating query embedding.") from e

    # Step 2: retrieve similar chunks.
    try:
        search_results = search_similar_chunks(
           query_embedding=query_embedding,
           document_ids=document_ids,
           top_k=TOP_K,
        )

        MAX_DISTANCE = 0.90

        search_results = [
            chunk
            for chunk in search_results
            if chunk["distance"] <= MAX_DISTANCE
        ]

    except RuntimeError:
        raise
    except Exception as e:
        logger.exception("Unexpected failure searching the vector store.")
        raise RuntimeError("Unexpected failure searching the vector store.") from e

    if not search_results:
        logger.info("No relevant chunks found for question: %r. Continuing to Gemini with empty context.", question)
        search_results = []

    # Remove duplicate chunks.
    seen = set()
    filtered_results = []

    for chunk in search_results:

        key = (
            chunk["filename"],
            chunk["chunk_number"],
        )

        if key in seen:
            continue

        seen.add(key)
        filtered_results.append(chunk)

    search_results = filtered_results
    search_results.sort(
        key=lambda x: x["distance"]
    )
    search_results = search_results[:5]

    for i, chunk in enumerate(search_results):
        chunk['id'] = i + 1
        chunk['source_type'] = 'user_document'
        chunk['chunk_id'] = chunk.get('metadata', {}).get('chunk_id', chunk.get('id', ''))

    logger.info(
        "Retrieved %d unique chunk(s) for question: %r",
        len(search_results),
        question,
    )

    # Step 3: build the prompt and generate the answer.
    prompt = _build_prompt(question, search_results, history=history)
    prompt = append_language_instruction(prompt, preferred_language)

    try:
        answer = generate_answer(prompt)
        answer = _validate_citations(answer, {c['id'] for c in search_results})
    except RuntimeError:
        raise
    except Exception as e:
        logger.exception("Unexpected failure generating answer via Gemini.")
        raise RuntimeError("Unexpected failure generating answer via Gemini.") from e

    logger.info("Successfully generated answer for question: %r", question)

    return {"answer": answer, "sources": search_results}

def _build_labour_law_prompt(question: str, chunks: List[Dict[str, Any]]) -> str:
    """
    Build the labour-law RAG prompt from chunks retrieved from the
    developer-owned `labour_laws` collection.

    Mirrors _build_prompt(), but cites each chunk by its legal source
    (Act name / category / year / source PDF) instead of by uploaded
    filename, since labour-law chunks have no single "user's document"
    to reference.

    Args:
        question: The user's natural-language question.
        chunks: Labour-law search results, as returned by
            app.services.vector_store_service.search_collection_chunks().

    Returns:
        The fully assembled prompt string.
    """
    context = "\n\n".join(
        f"""[Legal Source]
    Citation ID: {chunk["id"]}
    Act: {chunk["metadata"].get("act_name", "Unknown Act")}
    Category: {chunk["metadata"].get("category", "general")}
    Year: {chunk["metadata"].get("year", "unknown")}
    Source PDF: {chunk["metadata"].get("source_pdf", chunk["filename"])}
    Chunk: {chunk["chunk_number"]}/{chunk["total_chunks"]}

    {chunk["text"][:500]}"""
        for chunk in chunks
    )
    return _LABOUR_LAW_PROMPT_TEMPLATE.format(context=context, question=question)


def answer_labour_law_question(question: str, preferred_language: str = "en") -> Dict[str, Any]:
    """
    Answer a general Indian labour-law question using ONLY the
    developer-owned `labour_laws` ChromaDB collection - independent of
    any user, session, or uploaded document.

    This is the labour-law counterpart to answer_question(): same
    embed -> retrieve -> prompt -> Gemini -> {"answer", "sources"} flow,
    but retrieval is collection-wide (via search_collection_chunks(),
    added to vector_store_service.py in Change 1) rather than scoped to
    a document_id, and the prompt explicitly frames the context as
    coming from the statutory knowledge base rather than a user's own
    document.

    Args:
        question: The user's natural-language question. Must be a
            non-empty string.

    Returns:
        A dict of the form:
            {
                "answer": str,
                "sources": list,
            }
        If no relevant chunks are found in the labour_laws collection,
        "answer" is a fixed fallback message and "sources" is an empty
        list. Otherwise, "sources" contains the raw search results
        returned by search_collection_chunks() - each includes
        "metadata" with act_name, category, year, source_pdf,
        document_id, and chunk_number, so the caller can identify the
        legal source of every cited chunk.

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

    logger.info("Answering labour-law question: %r", question)

    # Step 1: embed the question. Same embedding flow as document RAG -
    # the question text itself doesn't change based on target collection.
    try:
        query_embedding = generate_query_embedding(question)
    except RuntimeError:
        raise
    except Exception as e:
        logger.exception("Unexpected failure generating query embedding.")
        raise RuntimeError("Unexpected failure generating query embedding.") from e

    # Step 2: retrieve similar chunks from the labour_laws collection,
    # with no document_id - this searches the entire knowledge base.
    try:
        search_results = search_collection_chunks(
            query_embedding=query_embedding,
            collection_name=LABOUR_LAW_COLLECTION_NAME,
            top_k=LABOUR_LAW_TOP_K,
        )

        MAX_DISTANCE = 0.90

        search_results = [
            chunk
            for chunk in search_results
            if chunk["distance"] <= MAX_DISTANCE
        ]

    except RuntimeError:
        raise
    except Exception as e:
        logger.exception("Unexpected failure searching the labour_laws collection.")
        raise RuntimeError(
            "Unexpected failure searching the labour_laws collection."
        ) from e

    if not search_results:
        logger.info(
            "No relevant labour-law chunks found for question: %r", question
        )
        return {"answer": None, "sources": []}

    # Remove duplicate chunks, same dedup/sort/cap pattern as document
    # RAG, keyed on source_pdf (falling back to filename) + chunk_number
    # since labour-law chunks are identified by their source PDF rather
    # than a user-uploaded filename.
    seen = set()
    filtered_results = []

    for chunk in search_results:

        key = (
            chunk["metadata"].get("source_pdf", chunk["filename"]),
            chunk["chunk_number"],
        )

        if key in seen:
            continue

        seen.add(key)
        filtered_results.append(chunk)

    search_results = filtered_results
    search_results.sort(
        key=lambda x: x["distance"]
    )
    search_results = search_results[:5]

    for i, chunk in enumerate(search_results):
        chunk['id'] = i + 1
        chunk['source_type'] = 'user_document'
        chunk['chunk_id'] = chunk.get('metadata', {}).get('chunk_id', chunk.get('id', ''))

    logger.info(
        "Retrieved %d unique labour-law chunk(s) for question: %r",
        len(search_results),
        question,
    )

    # Step 3: build the prompt and generate the answer.
    prompt = _build_labour_law_prompt(question, search_results)
    prompt = append_language_instruction(prompt, preferred_language)

    try:
        answer = generate_answer(prompt)
        answer = _validate_citations(answer, {c['id'] for c in search_results})
    except RuntimeError:
        raise
    except Exception as e:
        logger.exception("Unexpected failure generating answer via Gemini.")
        raise RuntimeError("Unexpected failure generating answer via Gemini.") from e

    logger.info(
        "Successfully generated labour-law answer for question: %r", question
    )

    return {"answer": answer, "sources": search_results}

HYBRID_NO_MATCHES_RESPONSE: Dict[str, Any] = {
    "answer": (
        "I couldn't find relevant information in either your document or "
        "the labour-law knowledge base."
    ),
    "sources": [],
}

_HYBRID_PROMPT_TEMPLATE = """
You are an AI Legal Assistant performing labour-law compliance analysis.

You are given TWO separate evidence sources for this question:

1. USER DOCUMENT CONTEXT - excerpts from the user's own uploaded
   employment document.
2. INDIAN LABOUR LAW CONTEXT - excerpts from the developer-maintained
   Indian labour-law knowledge base (statutes and related legal source
   PDFs).

{finding_context}

Rules:
1. START DIRECTLY WITH THE ANSWER. Do not introduce yourself or explain your scope.
2. Answer ONLY using the evidence supplied below. Never use outside knowledge.
3. When assessing compliance, compare what the USER DOCUMENT CONTEXT actually says against what the INDIAN LABOUR LAW CONTEXT actually states.
4. Never invent legal provisions, section numbers, or figures that are not present in the INDIAN LABOUR LAW CONTEXT.
5. If the retrieved INDIAN LABOUR LAW CONTEXT does not explicitly state whether the specific contract clause is compliant or non-compliant, DO NOT say "The retrieved labour-law context is insufficient". Instead, compare the contract clause against the retrieved provisions, explain what the retrieved provisions establish, identify any missing facts required for a definitive conclusion, and provide a useful conditional assessment.
6. Clearly distinguish, in your answer, what the user's document says from what the labour law says - never blend the two as if both came from the same source.
7. Do not treat general assumptions or common practice as if they were statutory requirements.
8. You MUST cite your sources by appending the exact [Citation ID] in brackets at the end of every sentence that relies on it.
9. Never invent a Citation ID. Only use IDs provided in the context.
10. Quote important language from either source whenever possible.
11. Keep the answer concise and professional.
12. Conversation history provides conversational context only. Legal conclusions must come from retrieved labour-law evidence. Contract facts must come from the retrieved user document. Never treat previous assistant statements as authoritative legal evidence.
13. If an EXISTING COMPLIANCE FINDING is provided above, you MUST explain that specific finding. Do not re-evaluate its Status. Your goal is to help the user understand why the report made that specific conclusion, based on the provided Analysis and Evidence.
14. FORMATTING RULE FOR LEGAL SOURCES: When the response contains a distinct legal provision, act, or official source that is important to the answer, format it as a compact bullet point.
    Format EXACTLY like this:
    - **[Legal Source Name]** — [concise explanation of what that source says]. **[Citation ID]**
    Provide a direct explanation first, then list the legal sources. Do NOT create separate headings like "Relevant Law". Do NOT turn ordinary conversational answers into bullets unnecessarily.

CONVERSATION HISTORY:
{history_block}

USER DOCUMENT CONTEXT:
{document_context}

INDIAN LABOUR LAW CONTEXT:
{law_context}

Question:
{question}

Answer:
"""


def _dedupe_sort_cap(
    results: List[Dict[str, Any]],
    key_fn,
    cap: int = 5,
) -> List[Dict[str, Any]]:
    """
    Shared dedup/sort/cap step for answer_hybrid_question(): drop
    duplicate chunks (as identified by key_fn), sort the remainder by
    ascending distance (most similar first), and keep at most `cap`.

    Mirrors the inline dedup/sort/cap pattern already used separately
    in answer_question() and answer_labour_law_question() - factored
    out here (rather than in those two functions) so this change stays
    additive and doesn't touch either existing function's body.

    Args:
        results: Search results to dedupe.
        key_fn: Callable mapping a result dict to its dedup key.
        cap: Maximum number of results to keep. Defaults to 5, matching
            the cap used by the existing single-source functions.

    Returns:
        Deduped, distance-sorted, capped list.
    """
    seen = set()
    deduped: List[Dict[str, Any]] = []

    for chunk in results:
        key = key_fn(chunk)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(chunk)

    deduped.sort(key=lambda x: (x.get("distance", 0.0), key_fn(x)))
    return deduped[:cap]


def _build_hybrid_prompt(
    question: str,
    document_chunks: List[Dict[str, Any]],
    labour_law_chunks: List[Dict[str, Any]],
    history: Optional[List[Message]] = None,
    compliance_finding: Optional[dict] = None,
) -> str:
    """
    Build the hybrid RAG prompt from two separately-labeled evidence
    blocks: the user's document chunks and the labour-law chunks.

    Unlike _build_prompt() / _build_labour_law_prompt(), this renders
    two distinct context sections (USER DOCUMENT CONTEXT / INDIAN
    LABOUR LAW CONTEXT) so Gemini never has to guess which source a
    given excerpt came from.

    Args:
        question: The user's natural-language question.
        document_chunks: Results from search_similar_chunks() for the
            active document. May be empty.
        labour_law_chunks: Results from search_collection_chunks() for
            the labour_laws collection. May be empty.

    Returns:
        The fully assembled prompt string.
    """
    if document_chunks:
        document_context = "\n\n".join(
            f"""[User Document]
    Citation ID: {chunk["id"]}
    Filename: {chunk["filename"]}
    Chunk: {chunk["chunk_number"]}/{chunk["total_chunks"]}

    {chunk["text"][:500]}"""
            for chunk in document_chunks
        )
    else:
        document_context = (
            "(no relevant excerpts retrieved from the user's document)"
        )

    if labour_law_chunks:
        law_context = "\n\n".join(
            f"""[Legal Source]
    Citation ID: {chunk["id"]}
    Act: {chunk["metadata"].get("act_name", "Unknown Act")}
    Category: {chunk["metadata"].get("category", "general")}
    Year: {chunk["metadata"].get("year", "unknown")}
    Source PDF: {chunk["metadata"].get("source_pdf", chunk["filename"])}
    Chunk: {chunk["chunk_number"]}/{chunk["total_chunks"]}

    {chunk["text"][:500]}"""
            for chunk in labour_law_chunks
        )
    else:
        law_context = (
            "(no relevant excerpts retrieved from the labour-law knowledge base)"
        )

    history_block = _format_history_for_prompt(history)

    finding_context = ""
    if compliance_finding:
        finding_context = f"""
==================================================
EXISTING COMPLIANCE FINDING (HIGH-PRIORITY CONTEXT):
==================================================
Topic: {compliance_finding.get('topic')}
Status: {compliance_finding.get('status')}
Analysis: {compliance_finding.get('analysis')}
Contract Evidence: {compliance_finding.get('contract_evidence')}
Indian Employment Law Provision: {compliance_finding.get('law_evidence')}
Recommendation: {compliance_finding.get('recommendation')}
==================================================
"""

    return _HYBRID_PROMPT_TEMPLATE.format(
        finding_context=finding_context,
        document_context=document_context,
        law_context=law_context,
        question=question,
        history_block=history_block,
    )


def _build_labour_law_query(question: str, contract_results: List[Dict[str, Any]]) -> str:
    """
    Deterministically construct an augmented search query for labour laws,
    using facts extracted from the retrieved contract chunks.
    """
    import re
    if not contract_results:
        return question
        
    keywords = re.compile(
        r"deduct|recover|overpayment|loan|advance|owe|salary|wage|remuneration|pay",
        re.IGNORECASE
    )
    
    extracted_sentences = []
    
    for chunk in contract_results:
        text = chunk.get("text", "")
        # Basic sentence splitting
        sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]
        for sentence in sentences:
            if keywords.search(sentence):
                if sentence not in extracted_sentences:
                    extracted_sentences.append(sentence)
                    
            if len(extracted_sentences) >= 3:
                break
        if len(extracted_sentences) >= 3:
            break
            
    if not extracted_sentences:
        return question
        
    facts = " ".join(extracted_sentences)
    # Keep it reasonably short
    if len(facts) > 500:
        facts = facts[:497] + "..."
        
    return f"{question} Contract facts: {facts}"


def answer_hybrid_question(question: str, document_ids: List[int], history: Optional[List[Message]] = None, preferred_language: str = "en", compliance_finding: Optional[dict] = None) -> Dict[str, Any]:
    """
    Answer a compliance/legal-comparison question by retrieving from
    BOTH the user's active document (employment_contracts, scoped to
    document_ids) and the developer-owned labour_laws collection, then
    sending both labeled contexts to Gemini in a single grounded
    prompt.

    This is the hybrid counterpart to answer_question() and
    answer_labour_law_question(): same overall
    embed -> retrieve -> prompt -> Gemini -> {"answer", "sources"} flow,
    but retrieval is dual (one document-scoped call via
    search_similar_chunks(), one collection-wide call via
    search_collection_chunks()) and the two result sets are kept
    labeled rather than merged together.

    Only ONE query embedding is generated and reused for both retrieval
    calls.

    Args:
        question: The user's natural-language question. Must be a
            non-empty string.
        document_ids: IDs of the user's active documents to search.

    Returns:
        A dict of the form:
            {
                "answer": str,
                "sources": list,
            }
        If no relevant chunks are found in either source, "answer" is a
        fixed fallback message and "sources" is an empty list.
        Otherwise "sources" is a single combined list - each item is a
        result dict in the same shape returned by search_similar_chunks()
        / search_collection_chunks(), with one added field:
            "source_type": "user_document" | "labour_law"
        so callers can identify (and filter/group by) which evidence
        source each chunk came from. All existing fields (id, text,
        distance, document_id, filename, chunk_number, total_chunks,
        user_id, metadata - including act_name/category/year/source_pdf
        for labour-law chunks) are preserved unchanged.

    Raises:
        ValueError: If `question` is empty or not a string.
        RuntimeError: If any unexpected failure occurs during embedding
            generation, either retrieval call, or answer generation.
            Errors already raised as RuntimeError by the underlying
            services propagate unchanged; other unexpected exceptions
            are wrapped in a RuntimeError for a consistent error
            contract.
    """
    if not isinstance(question, str) or not question.strip():
        raise ValueError("question must be a non-empty string.")
    question = question.strip()

    logger.info(
        "Answering hybrid question (document_ids=%s): %r", document_ids, question
    )

    # Step 1: rewrite query (if history exists) and embed it for document retrieval
    rewritten_query = _rewrite_query(question, history)
    try:
        doc_query_embedding = generate_query_embedding(rewritten_query)
    except RuntimeError:
        raise
    except Exception as e:
        logger.exception("Unexpected failure generating query embedding.")
        raise RuntimeError("Unexpected failure generating query embedding.") from e

    MAX_DISTANCE = 0.90

    # Step 2: retrieve user-document chunks
    try:
        document_results = search_similar_chunks(
            query_embedding=doc_query_embedding,
            document_ids=document_ids,
            top_k=TOP_K,
        )
        document_results = [
            chunk for chunk in document_results if chunk["distance"] <= MAX_DISTANCE
        ]
    except RuntimeError:
        raise
    except Exception as e:
        logger.exception(
            "Unexpected failure searching the user's document (document_id=%s).",
            document_id,
        )
        raise RuntimeError("Unexpected failure searching the user's document.") from e

    # Dedup + sort + cap document results FIRST so we have clean facts
    document_results = _dedupe_sort_cap(
        document_results,
        key_fn=lambda c: (c["filename"], c["chunk_number"]),
    )

    # Step 3: Extract facts and construct labour-law search query
    labour_law_query = _build_labour_law_query(rewritten_query, document_results)
    
    logger.info("Constructed augmented labour-law query: %r", labour_law_query)
    
    try:
        law_query_embedding = generate_query_embedding(labour_law_query)
    except RuntimeError:
        raise
    except Exception as e:
        logger.exception("Unexpected failure generating labour-law query embedding.")
        raise RuntimeError("Unexpected failure generating labour-law query embedding.") from e

    # Step 4: retrieve labour-law chunks using factual augmented query
    try:
        labour_law_results = search_collection_chunks(
            query_embedding=law_query_embedding,
            collection_name=LABOUR_LAW_COLLECTION_NAME,
            top_k=LABOUR_LAW_TOP_K,
        )
        labour_law_results = [
            chunk for chunk in labour_law_results if chunk["distance"] <= MAX_DISTANCE
        ]
    except RuntimeError:
        raise
    except Exception as e:
        logger.exception("Unexpected failure searching the labour_laws collection.")
        raise RuntimeError(
            "Unexpected failure searching the labour_laws collection."
        ) from e

    # Dedup + sort + cap labour-law results
    labour_law_results = _dedupe_sort_cap(
        labour_law_results,
        key_fn=lambda c: (c["metadata"].get("source_pdf", c["filename"]), c["chunk_number"]),
    )

    if not document_results and not labour_law_results:
        logger.info("No relevant chunks found for hybrid question: %r", question)
        return dict(HYBRID_NO_MATCHES_RESPONSE)

    logger.info(
        "Retrieved %d document chunk(s) and %d labour-law chunk(s) for "
        "hybrid question: %r",
        len(document_results), len(labour_law_results), question,
    )


    # Assign IDs sequentially across both sets
    current_id = 1
    for chunk in document_results:
        chunk['id'] = current_id
        chunk['source_type'] = 'user_document'
        chunk['chunk_id'] = chunk.get('metadata', {}).get('chunk_id', chunk.get('id', ''))
        current_id += 1
    for chunk in labour_law_results:
        chunk['id'] = current_id
        chunk['source_type'] = 'labour_law'
        chunk['chunk_id'] = chunk.get('metadata', {}).get('chunk_id', chunk.get('id', ''))
        current_id += 1

    # Step 3: build the combined, labeled prompt and generate the answer.
    prompt = _build_hybrid_prompt(question, document_results, labour_law_results, history=history, compliance_finding=compliance_finding)
    prompt = append_language_instruction(prompt, preferred_language)

    try:
        answer = generate_answer(prompt)
        answer = _validate_citations(answer, {c['id'] for c in document_results + labour_law_results})
    except RuntimeError:
        raise
    except Exception as e:
        logger.exception("Unexpected failure generating hybrid answer via Gemini.")
        raise RuntimeError(
            "Unexpected failure generating hybrid answer via Gemini."
        ) from e

    labeled_sources = document_results + labour_law_results

    logger.info("Successfully generated hybrid answer for question: %r", question)

    return {"answer": answer, "sources": labeled_sources}