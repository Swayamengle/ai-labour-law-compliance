import sys
import logging

logging.basicConfig(level=logging.INFO, stream=sys.stdout)
sys.path.append(r"c:\Users\swaya\OneDrive\Desktop\Legal-ai-project\backend")

# Mock generate_answer BEFORE importing anything else
import app.services.gemini_service

def mock_generate_answer(prompt):
    if "Can my employer deduct money from my salary?" in prompt:
        return "Can my employer deduct money from my salary? deductions, withholdings, recovery of amounts owed, salary deductions"
    elif "What does my employment contract say about deductions?" in prompt:
        return "What does my employment contract say about deductions? deductions, withholdings, recovery, salary deductions, amounts owed"
    elif "Are the deductions in my contract legal under the Code on Wages?" in prompt:
        return "Are the deductions in my contract legal under the Code on Wages? deductions from wages, permissible deductions, statutory deductions, recovery"
    elif "My contract allows deductions for advances." in prompt:
        return "My contract allows deductions for advances. advance recovery, wage deductions, withholdings"
    elif "Is that legal?" in prompt:
        return "Is it legal for my contract to allow recovery of overpayments? recovery, overpayments, deductions, legality"
    return "MOCKED FINAL ANSWER"

app.services.gemini_service.generate_answer = mock_generate_answer

from app.models.message import Message, MessageRole
from app.services.rag_service import _rewrite_query, answer_hybrid_question
from app.services.query_service import generate_query_embedding
from app.services.vector_store_service import search_similar_chunks

DOCUMENT_ID = 78

def safe_print(text):
    print(text.encode('ascii', 'replace').decode('ascii'))

print("=" * 50)
print("TEST 1")
print("=" * 50)
q1 = "Can my employer deduct money from my salary?"
exp1 = _rewrite_query(q1, [])
print(f"Original: {q1}")
print(f"Expanded: {exp1}")
emb1 = generate_query_embedding(exp1)
res1 = search_similar_chunks(emb1, [DOCUMENT_ID], top_k=71, similarity_threshold=1.0)
c52_1 = next((c for c in res1 if c['chunk_number'] == 52), None)
if c52_1:
    print(f"Chunk 52 Rank: {res1.index(c52_1) + 1}, Distance: {c52_1['distance']:.4f}")
else:
    print("Chunk 52 NOT FOUND")

print("\n" + "=" * 50)
print("TEST 2")
print("=" * 50)
q2 = "What does my employment contract say about deductions?"
exp2 = _rewrite_query(q2, [])
print(f"Original: {q2}")
print(f"Expanded: {exp2}")
emb2 = generate_query_embedding(exp2)
res2 = search_similar_chunks(emb2, [DOCUMENT_ID], top_k=71, similarity_threshold=1.0)
c52_2 = next((c for c in res2 if c['chunk_number'] == 52), None)
if c52_2:
    print(f"Chunk 52 Rank: {res2.index(c52_2) + 1}, Distance: {c52_2['distance']:.4f}")
else:
    print("Chunk 52 NOT FOUND")

print("\n" + "=" * 50)
print("TEST 3")
print("=" * 50)
q3 = "Are the deductions in my contract legal under the Code on Wages?"
print(f"Original: {q3}")
result3 = answer_hybrid_question(q3, document_ids=[DOCUMENT_ID], history=[])
sources3 = result3.get("sources", [])
contract_sources = [s for s in sources3 if s.get("source_type") == "user_document"]
law_sources = [s for s in sources3 if s.get("source_type") == "labour_law"]
print(f"Contract Chunks Retrieved: {[c['chunk_number'] for c in contract_sources]}")
for c in law_sources:
    pdf = c.get("metadata", {}).get("source_pdf", "")
    safe_print(f"  Law Rank {law_sources.index(c)+1}: Chunk {c['chunk_number']} (Dist {c['distance']:.4f}) in {pdf}")
    safe_print(f"  Text: {c['text'][:80]}...")

print("\n" + "=" * 50)
print("TEST 4")
print("=" * 50)
q4 = "My contract allows deductions for advances."
exp4 = _rewrite_query(q4, [])
print(f"Original: {q4}")
print(f"Expanded: {exp4}")

print("\n" + "=" * 50)
print("TEST 5")
print("=" * 50)
h5 = [
    Message(role=MessageRole.USER, content="My contract allows recovery of overpayments."),
    Message(role=MessageRole.ASSISTANT, content="Okay, noted.")
]
q5 = "Is that legal?"
exp5 = _rewrite_query(q5, h5)
print(f"Original: {q5}")
print(f"Expanded: {exp5}")
