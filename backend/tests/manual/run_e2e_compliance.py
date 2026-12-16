import asyncio
import sys
import json
from sqlalchemy.orm import Session
from app.database.session import SessionLocal
from app.models.document import Document
from app.services.compliance_service import generate_compliance_report

async def run_e2e():
    db: Session = SessionLocal()
    try:
        # Get the first employment contract document
        doc = db.query(Document).filter(Document.filename.like("%contract%")).first()
        if not doc:
            doc = db.query(Document).first()
            
        if not doc:
            print("No documents found in the database. Cannot perform E2E test.")
            sys.exit(1)
            
        print(f"Running E2E Compliance Test on Document ID: {doc.id}, Filename: {doc.filename}")
        
        results = await generate_compliance_report(doc.id)
        
        print(f"Generated {len(results)} findings.")
        for r in results:
            print(f"\n--- Topic: {r.topic} ---")
            print(f"Status: {r.status}")
            print(f"Risk Level: {r.risk_level}")
            print(f"Contract Evidence: {r.contract_evidence}")
            print(f"Law Evidence: {r.law_evidence}")
            print(f"Analysis: {r.analysis}")
            print(f"Recommendation: {r.recommendation}")
            print(f"Citations used: {[c.id for c in r.citations]}")
            
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(run_e2e())
