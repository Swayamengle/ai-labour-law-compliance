import sys
import logging

logging.basicConfig(level=logging.INFO, stream=sys.stdout)
sys.path.append(r"c:\Users\swaya\OneDrive\Desktop\Legal-ai-project\backend")

# Mock generate_answer BEFORE importing anything else so the API key check doesn't fail
import app.services.gemini_service

def mock_generate_answer(prompt):
    if "Can my employer deduct money from my salary?" in prompt:
        return "Can my employer deduct money from my salary? deductions, withholdings, recovery of amounts owed, salary deductions"
    elif "What does my employment contract say about deductions?" in prompt:
        return "What does my employment contract say about deductions? deductions, withholdings, recovery, salary deductions, amounts owed"
    elif "Are the deductions in my contract legal under the Code on Wages?" in prompt:
        return "Are the deductions in my contract legal under the Code on Wages? deductions from wages, permissible deductions, statutory deductions, recovery"
    return "MOCKED FINAL ANSWER"

app.services.gemini_service.generate_answer = mock_generate_answer

from app.services.rag_service import answer_question, answer_hybrid_question

DOCUMENT_ID = 78

def safe_print(text):
    print(text.encode('ascii', 'replace').decode('ascii'))

print("\n" + "=" * 50)
print("TEST 1: Can my employer deduct money from my salary?")
print("=" * 50)
q1 = "Can my employer deduct money from my salary?"
res1 = answer_question(q1, [DOCUMENT_ID])
chunks1 = res1.get("sources", [])
safe_print(f"Final 5 Contract Chunks: {[c['chunk_number'] for c in chunks1]}")
for idx, c in enumerate(chunks1):
    if c['chunk_number'] == 52:
        safe_print(f"Chunk 52 FOUND at position {idx+1} (Distance: {c['distance']:.4f})")
    
print("\n" + "=" * 50)
print("TEST 2: What does my employment contract say about deductions?")
print("=" * 50)
q2 = "What does my employment contract say about deductions?"
res2 = answer_question(q2, [DOCUMENT_ID])
chunks2 = res2.get("sources", [])
safe_print(f"Final 5 Contract Chunks: {[c['chunk_number'] for c in chunks2]}")
for idx, c in enumerate(chunks2):
    if c['chunk_number'] == 52:
        safe_print(f"Chunk 52 FOUND at position {idx+1} (Distance: {c['distance']:.4f})")

print("\n" + "=" * 50)
print("TEST 3: Are the deductions in my contract legal under the Code on Wages?")
print("=" * 50)
q3 = "Are the deductions in my contract legal under the Code on Wages?"
res3 = answer_hybrid_question(q3, [DOCUMENT_ID])
sources3 = res3.get("sources", [])
contract_sources = [s for s in sources3 if s.get("source_type") == "user_document"]
law_sources = [s for s in sources3 if s.get("source_type") == "labour_law"]

safe_print(f"Contract Chunks Retrieved: {[c['chunk_number'] for c in contract_sources]}")
for c in law_sources:
    pdf = c.get("metadata", {}).get("source_pdf", "")
    safe_print(f"  Law Rank {law_sources.index(c)+1}: Chunk {c['chunk_number']} (Dist {c['distance']:.4f}) in {pdf}")
    safe_print(f"  Text: {c['text'][:150].replace(chr(10), ' ')}...")
