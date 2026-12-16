import asyncio
import json
import sys
import os
import logging
from dotenv import load_dotenv

# Add backend to path so imports work
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, BACKEND_DIR)
load_dotenv(os.path.join(BACKEND_DIR, '.env'))

from app.core.config import TEST_RESULTS_DIR
from app.database.session import SessionLocal
from app.models.document import Document
from app.services.compliance_service import generate_compliance_report

logging.basicConfig(level=logging.INFO)

async def run_test():
    db = SessionLocal()
    # Get the latest document that is successfully extracted
    doc = db.query(Document).filter(Document.extraction_status == 'TEXT_EXTRACTED').order_by(Document.id.desc()).first()
    
    if not doc:
        print("No extracted document found.")
        return
        
    print(f"Testing on Document ID: {doc.id}, Filename: {doc.original_filename}")
    
    # We will run this 3 times and save the outputs
    results = []
    
    for i in range(3):
        print(f"--- RUN {i+1} ---")
        findings = await generate_compliance_report(doc.id)
        
        # We need to capture the findings as dictionaries for comparison
        run_res = []
        for f in findings:
            run_res.append({
                "topic": f.topic,
                "status": f.status,
                "contract_evidence": f.contract_evidence,
                "law_evidence": f.law_evidence,
                "citations_count": len(f.citations)
            })
        results.append(run_res)
        
    out_dir = TEST_RESULTS_DIR / "manual"
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "rag_test_results.json", "w") as f:
        json.dump(results, f, indent=2)
        
    print("Test completed. Checking for differences...")
    
    if results[0] == results[1] == results[2]:
        print("ALL RUNS ARE IDENTICAL!")
    else:
        print("DIFFERENCES FOUND!")

if __name__ == "__main__":
    asyncio.run(run_test())
