from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.document import Document
from app.schemas.compliance import ComplianceReportResponse
from app.services.compliance_service import generate_compliance_report

router = APIRouter(prefix="/documents", tags=["compliance"])

@router.post("/{document_id}/compliance-report", response_model=ComplianceReportResponse)
async def create_compliance_report(document_id: int, db: Session = Depends(get_db)):
    """
    Generate a full Compliance Report for a specific employment document.
    """
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    if document.extraction_status != "TEXT_EXTRACTED":
        raise HTTPException(
            status_code=400, 
            detail="Document is not ready. Please wait for processing to finish."
        )

    try:
        findings = await generate_compliance_report(document_id=document_id)
        
        return ComplianceReportResponse(
            document_id=document_id,
            findings=findings
        )
    except Exception as e:
        import logging
        logging.exception("Failed to generate compliance report")
        raise HTTPException(status_code=500, detail="An error occurred while generating the compliance report.")
