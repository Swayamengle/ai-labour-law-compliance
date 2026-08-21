import asyncio
import sys
from sqlalchemy.orm import Session
from app.database.session import SessionLocal
from app.models.document import Document
from app.services.compliance_service import (
    COMPLIANCE_TOPICS,
    _run_gemini_compliance
)
from app.services.query_service import generate_query_embedding
from app.services.vector_store_service import search_similar_chunks, search_collection_chunks
from app.services.rag_service import TOP_K, LABOUR_LAW_TOP_K, LABOUR_LAW_COLLECTION_NAME, _dedupe_sort_cap

import asyncio
import sys
from sqlalchemy.orm import Session
from app.database.session import SessionLocal
from app.models.document import Document
from app.services.compliance_service import generate_compliance_report
from unittest.mock import patch

async def run_diagnostic_e2e():
    db: Session = SessionLocal()
    try:
        doc = db.query(Document).filter(Document.filename.like("%ilide.info-india-employment-agreement%")).first()
        if not doc:
            print("Could not find the specified employment agreement in the database.")
            sys.exit(1)
            
        print(f"Running Diagnostic E2E Compliance Test on Document ID: {doc.id}, Filename: {doc.filename}\n")
        
        # We will patch _run_gemini_batch and _run_gemini_compliance to count calls
        import app.services.compliance_service as cs
        with patch('app.services.compliance_service._run_gemini_batch', side_effect=cs._run_gemini_batch) as mock_batch, \
             patch('app.services.compliance_service._run_gemini_compliance', side_effect=cs._run_gemini_compliance) as mock_single:
             
            findings = await generate_compliance_report(doc.id)
            
            print(f"--- COMPLETE DIAGNOSTIC REPORT ---")
            print(f"Total Gemini Batched Calls: {mock_batch.call_count}")
            print(f"Total Gemini Single Calls: {mock_single.call_count}")
            print(f"Total API Requests: {mock_batch.call_count + mock_single.call_count}\n")
            
            for f in findings:
                print(f"1. Topic name: {f.topic}")
                print(f"2. Final compliance status: {f.status}")
                print(f"3. Risk level: {f.risk_level}")
                print(f"4. Citation IDs used: {[c.id for c in f.citations]}")
                print(f"5. Recommendation: {f.recommendation}")
                print(f"6. Applicability: {f.applicability}")
                print(f"7. Presence status (MCD): {f.presence_status}")
                print("-" * 50)
                
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(run_diagnostic_e2e())
