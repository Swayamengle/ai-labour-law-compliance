import sys
import os

# Ensure the backend directory is in the Python path so we can import 'app'
backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.services.ai_decision_service import _is_compliance_question
from app.services.rag_service import (
    _build_hybrid_prompt,
    _dedupe_sort_cap,
    TOP_K,
    LABOUR_LAW_TOP_K,
    LABOUR_LAW_COLLECTION_NAME
)
from app.services.query_service import generate_query_embedding
from app.services.vector_store_service import search_similar_chunks, search_collection_chunks

def main():
    question = "My employment contract says the company can deduct amounts I owe, including overpayments, loans and advances. Is this clause compliant with the Code on Wages, 2019?"
    document_id = 78
    
    print("=" * 80)
    print("END-TO-END HYBRID RAG DIAGNOSTIC")
    print("=" * 80)
    
    # 1. Routing Decision
    is_compliance = _is_compliance_question(question)
    mode = "Hybrid" if is_compliance else "Document"
    print(f"1. Routing decision: {mode}")
    print(f"   Reason: _is_compliance_question returned {is_compliance} for the input question.\n")
    
    # 2. Employment Contract Retrieval
    print("2. Employment-contract retrieval:")
    query_embedding = generate_query_embedding(question)
    
    MAX_DISTANCE = 0.90
    
    doc_results = search_similar_chunks(
        query_embedding=query_embedding,
        document_id=document_id,
        top_k=TOP_K,
    )
    doc_results = [c for c in doc_results if c["distance"] <= MAX_DISTANCE]
    doc_results = _dedupe_sort_cap(doc_results, key_fn=lambda c: (c["filename"], c["chunk_number"]))
    
    contract_has_clause_17 = False
    for i, res in enumerate(doc_results):
        dist = res.get("distance", 0.0)
        cos = 1.0 - (dist / 2.0)
        chunk = res.get("chunk_number", "Unknown")
        text = res.get("text", "")
        
        text_lower = text.lower()
        if "17" in text_lower and "deduction" in text_lower:
            contract_has_clause_17 = True
        
        print(f"   Rank {i+1} | Dist {dist:.4f} | Cosine {cos:.4f} | Chunk {chunk} | SourceType: user_document")
        print(f"   Text: {text[:250]}...\n")
        
    # 3. Labour Law Retrieval
    print("3. Labour-law retrieval:")
    law_results = search_collection_chunks(
        query_embedding=query_embedding,
        collection_name=LABOUR_LAW_COLLECTION_NAME,
        top_k=LABOUR_LAW_TOP_K,
    )
    law_results = [c for c in law_results if c["distance"] <= MAX_DISTANCE]
    law_results = _dedupe_sort_cap(law_results, key_fn=lambda c: (c["metadata"].get("source_pdf", c["filename"]), c["chunk_number"]))
    
    for i, res in enumerate(law_results):
        dist = res.get("distance", 0.0)
        cos = 1.0 - (dist / 2.0)
        metadata = res.get("metadata", {})
        act = metadata.get("act_name", "Unknown")
        pdf = metadata.get("source_pdf", "Unknown")
        chunk = res.get("chunk_number", "Unknown")
        text = res.get("text", "")
                
        print(f"   Rank {i+1} | Dist {dist:.4f} | Cosine {cos:.4f} | Act: {act}")
        print(f"   Source PDF: {pdf} | Chunk {chunk} | SourceType: labour_law")
        print(f"   Text: {text[:250]}...\n")
        
    # 4. Hybrid Prompt Construction
    prompt = _build_hybrid_prompt(question, doc_results, law_results)
    print("=" * 80)
    print("4. EXACT FINAL HYBRID PROMPT")
    print("=" * 80)
    print(prompt)
    print("=" * 80)
    
    # 5. Evaluate Context
    prompt_lower = prompt.lower()
    
    # Looking for statutory concepts in the final text
    sec_18 = "18" in prompt_lower and ("deduction" in prompt_lower)
    permitted_cat = "deductions which may be made" in prompt_lower or "category" in prompt_lower or "categories" in prompt_lower
    limit_50 = "fifty per cent" in prompt_lower or "50%" in prompt_lower or "one-half" in prompt_lower or "one half" in prompt_lower
    loans_advances = "loan" in prompt_lower or "advance" in prompt_lower or "overpayment" in prompt_lower
    
    correct_labels = "[user document]" in prompt.lower() and "[legal source]" in prompt.lower()
    
    print("\n" + "=" * 80)
    print("PASS/FAIL SUMMARY TABLE")
    print("=" * 80)
    print(f"{'Requirement':<45} | {'Found?':<6} | {'Details'}")
    print("-" * 80)
    
    def status(found): return "YES" if found else "NO"
    
    print(f"{'Contract Clause 17.1':<45} | {status(contract_has_clause_17):<6} | Found in the retrieved contract chunks")
    print(f"{'Code on Wages Section 18':<45} | {status(sec_18):<6} | Section 18 found in the prompt")
    print(f"{'Permitted deduction categories':<45} | {status(permitted_cat):<6} | Relevant keywords found in the prompt")
    print(f"{'50% deduction restriction':<45} | {status(limit_50):<6} | 50% limit mentioned in the prompt")
    print(f"{'Advances/overpayments/loans provisions':<45} | {status(loans_advances):<6} | Loans/advances keywords found in the prompt")
    print(f"{'Correct source_type labels':<45} | {status(correct_labels):<6} | Both document and legal source tags exist")
    print(f"{'Correct Hybrid routing':<45} | {status(is_compliance):<6} | Question recognized as compliance")

if __name__ == "__main__":
    main()
