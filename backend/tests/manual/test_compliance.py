import asyncio
import os
import sys

# Ensure the backend directory is in path
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.database.session import SessionLocal
from app.models.document import Document
from app.services.compliance_service import generate_compliance_report

async def run_test():
    db = SessionLocal()
    # Find any indexed document
    doc = db.query(Document).filter(Document.status == "INDEXED").first()
    db.close()
    
    if not doc:
        print("No indexed document found to test.")
        return

    print(f"Using document ID: {doc.id}")
    
    results = []
    for i in range(3):
        print(f"\n--- Run {i+1} ---")
        try:
            findings = await generate_compliance_report(doc.id)
            run_result = {}
            for f in findings:
                run_result[f.topic] = f.presence_status
            results.append(run_result)
            print("Run completed successfully.")
        except Exception as e:
            print(f"Run failed: {e}")
            
    print("\n--- Summary Comparison ---")
    all_match = True
    topics = results[0].keys() if results else []
    for topic in topics:
        vals = [r.get(topic) for r in results]
        print(f"{topic}: {vals}")
        if len(set(vals)) > 1:
            all_match = False
            
    if all_match:
        print("\nSUCCESS: All runs produced consistent presence statuses.")
    else:
        print("\nFAILURE: Runs produced inconsistent results.")

if __name__ == "__main__":
    asyncio.run(run_test())
