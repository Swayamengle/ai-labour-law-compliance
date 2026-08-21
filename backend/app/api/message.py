"""
message.py (API layer)

Dedicated router for Message endpoints -- kept separate from
app/api/chat.py since Chat and Message are distinct resources.

This route's only responsibilities are: validate the request,
authenticate the user, call conversation_service, and return its
result. It has no knowledge of Gemini, ChromaDB, embeddings, OCR, or
retrieval -- all of that lives behind conversation_service /
ai_decision_service.
"""

import logging

from fastapi import APIRouter, Depends, status, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.auth.dependencies import get_db, get_current_user
from app.models.user import User
from app.models.message import Message
from app.models.chat import Chat
from app.models.document import Document
from app.models.chat_document import ChatDocument
from app.services.chat_service import get_chat_for_user
from app.schemas.message import SendMessageRequest, SendMessageResponse, ComplianceReportResponse
from app.services.conversation_service import send_message

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chats/{chat_id}/messages", tags=["messages"])


@router.post("", response_model=SendMessageResponse, status_code=status.HTTP_201_CREATED)
def send_message_endpoint(
    chat_id: int,
    payload: SendMessageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return send_message(
        db,
        current_user,
        chat_id,
        payload.message,
    )

@router.post("/compliance-report", response_model=ComplianceReportResponse, status_code=status.HTTP_201_CREATED)
def generate_compliance_report_endpoint(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.services.conversation_service import generate_compliance_report_for_chat
    return generate_compliance_report_for_chat(
        db,
        current_user,
        chat_id,
    )

@router.get("/{message_id}/pdf")
def get_message_pdf_report_endpoint(
    chat_id: int,
    message_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Verify chat ownership
    chat = get_chat_for_user(db, current_user, chat_id)
    
    # Verify message exists in this chat
    message = db.query(Message).filter(
        Message.id == message_id,
        Message.chat_id == chat.id
    ).first()
    
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
        
    if not message.response_metadata or message.response_metadata.get("type") != "compliance_report":
        raise HTTPException(status_code=400, detail="This message does not contain a compliance report")
        
    findings = message.response_metadata.get("findings", [])
    if not findings:
        raise HTTPException(status_code=400, detail="Compliance report contains no findings")
        
    # Get active document name if available
    doc_name = "Document"
    chat_doc = db.query(ChatDocument).filter(
        ChatDocument.chat_id == chat.id,
        ChatDocument.status == "active"
    ).order_by(ChatDocument.attached_at.desc()).first()
    if chat_doc:
        doc = db.query(Document).filter(Document.id == chat_doc.document_id).first()
        if doc:
            doc_name = doc.original_filename
            
    from app.services.pdf_report_service import generate_pdf_report
    pdf_buffer = generate_pdf_report(findings, doc_name)
    
    return Response(
        content=pdf_buffer.getvalue(),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="Compliance_Report.pdf"'
        }
    )