import sys
import logging
from unittest.mock import patch

logging.basicConfig(level=logging.INFO, stream=sys.stdout)
sys.path.append(r"c:\Users\swaya\OneDrive\Desktop\Legal-ai-project\backend")

from app.models.document import Document
from app.models.message import Message, MessageRole
from app.services.ai_decision_service import resolve_answer

DOCUMENT = Document(id=78, filename="contract.pdf", user_id=1)

def safe_print(text):
    print(text.encode('ascii', 'replace').decode('ascii'))

def run_test(label, question, history=None, active_doc=DOCUMENT, expect_answer_content=None):
    safe_print(f"\n{'='*50}\n{label}\n{'='*50}")
    safe_print(f"Q: {question}")
    result = resolve_answer(question, history or [], [active_doc] if active_doc else [])
    safe_print(f"Mode: {result['mode']}")
    if expect_answer_content:
        safe_print(f"Answer snippet: {result['answer'][:200]}...")
    return result

def mock_generate_answer(prompt):
    if "Can my employer deduct money from my salary?" in prompt:
        return "Can my employer deduct money from my salary? deductions, withholdings, recovery of amounts owed, salary deductions"
    elif "What does my employment contract say about deductions?" in prompt:
        return "What does my employment contract say about deductions? deductions, withholdings, recovery, salary deductions, amounts owed"
    elif "Are the deductions in my contract legal under the Code on Wages?" in prompt:
        return "Are the deductions in my contract legal under the Code on Wages? deductions from wages, permissible deductions, statutory deductions, recovery"
    elif "What is the capital of India?" in prompt:
        return "The capital of India is New Delhi."
    elif "What is the minimum wage in Maharashtra?" in prompt:
        return "The minimum wage is..."
    elif "What are maternity leave rules in India?" in prompt:
        return "Maternity leave rules..."
    elif "What are permissible deductions from wages?" in prompt:
        return "Permissible deductions..."
    return "MOCKED FINAL ANSWER"

patcher1 = patch('app.services.ai_decision_service.generate_answer', side_effect=mock_generate_answer)
patcher2 = patch('app.services.rag_service.generate_answer', side_effect=mock_generate_answer)
patcher1.start()
patcher2.start()

# Test A
run_test("TEST A: Drinking age (with doc)", "What is the drinking age in Maharashtra?")

# Test B
run_test("TEST B: Capital of India (with doc)", "What is the capital of India?", expect_answer_content=True)

# Test C
run_test("TEST C: Minimum wage", "What is the minimum wage in Maharashtra?")

# Test D
run_test("TEST D: Maternity leave", "What are maternity leave rules in India?")

# Test E
run_test("TEST E: Permissible deductions", "What are permissible deductions from wages?")

# Test F
run_test("TEST F: Contract deductions", "What does my contract say about deductions?")

# Test G
run_test("TEST G: Legal deductions", "Are the deductions in my contract legally permissible under the Code on Wages?")

# Test H
history_H = [
    Message(role=MessageRole.USER, content="Are the deductions in my contract legal?"),
    Message(role=MessageRole.ASSISTANT, content="Yes.", response_metadata={"mode": "hybrid"})
]
run_test("TEST H: Hybrid Follow-up", "What about the second type?", history=history_H)

# Test I
history_I = [
    Message(role=MessageRole.USER, content="Are the deductions in my contract legal?"),
    Message(role=MessageRole.ASSISTANT, content="Yes.", response_metadata={"mode": "hybrid"})
]
run_test("TEST I: Hybrid -> General Escape", "What is the capital of India?", history=history_I, expect_answer_content=True)

# Test J
history_J = [
    Message(role=MessageRole.USER, content="What does my contract say about notice period?"),
    Message(role=MessageRole.ASSISTANT, content="It says 30 days.", response_metadata={"mode": "document"})
]
run_test("TEST J: Document Follow-up", "What about the termination clause?", history=history_J)

# Test K
history_K = [
    Message(role=MessageRole.USER, content="What does my contract say about notice period?"),
    Message(role=MessageRole.ASSISTANT, content="It says 30 days.", response_metadata={"mode": "document"})
]
run_test("TEST K: Document -> General Escape", "What is the capital of India?", history=history_K, expect_answer_content=True)
