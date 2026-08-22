import sys
import os
import asyncio
from dotenv import load_dotenv

# Add backend to path
sys.path.append(os.getcwd())
load_dotenv()

from app.services.ai_decision_service import resolve_answer
from app.models.message import Message

def run_test(name, question):
    print(f"\n--- {name} ---")
    print(f"User: {question}")
    result = resolve_answer(question=question, history=[], active_document=None)
    print(f"AI: {result['answer']}")

run_test("TEST 1", "What do you do?")
run_test("TEST 2", "Can you make me a pancake?")
run_test("TEST 3", "What are my rights if my employer doesn't pay my salary?")
run_test("TEST 4", "Can you analyze my employment contract?")
run_test("TEST 5", "What programming language should I learn?")
run_test("TEST 6", "Is 9 hours of work per day legal in India?")
