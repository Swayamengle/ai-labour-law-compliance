from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
from sqlalchemy import desc

from app.auth.dependencies import get_db, get_current_user
from app.models.user import User
from app.models.support import SupportConversation, SupportMessage
from app.schemas.support import (
    SupportConversationCreate,
    SupportConversationResponse,
    SupportConversationListResponse,
    SupportMessageCreate,
    SupportMessageResponse
)
from app.services.support_websocket import manager
from datetime import datetime, timezone

router = APIRouter(
    prefix="/support",
    tags=["Support"]
)

@router.get("/conversations", response_model=List[SupportConversationListResponse])
def get_user_conversations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conversations = db.query(SupportConversation).filter(SupportConversation.user_id == current_user.id).order_by(desc(SupportConversation.last_message_at)).all()
    
    result = []
    for conv in conversations:
        unread_count = db.query(SupportMessage).filter(
            SupportMessage.conversation_id == conv.id,
            SupportMessage.sender_role == "ADMIN",
            SupportMessage.read_at.is_(None)
        ).count()
        
        last_message = db.query(SupportMessage).filter(
            SupportMessage.conversation_id == conv.id
        ).order_by(desc(SupportMessage.created_at)).first()
        
        preview = last_message.content[:100] + ("..." if len(last_message.content) > 100 else "") if last_message else None
        
        # Convert to dictionary or format for response
        conv_dict = {
            "id": conv.id,
            "user_id": conv.user_id,
            "status": conv.status,
            "subject": conv.subject,
            "created_at": conv.created_at,
            "updated_at": conv.updated_at,
            "last_message_at": conv.last_message_at,
            "unread_count": unread_count,
            "last_message_preview": preview
        }
        result.append(conv_dict)
    
    return result

@router.post("/conversations", response_model=SupportConversationResponse)
def create_conversation(
    payload: SupportConversationCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not payload.subject.strip() or not payload.message.strip():
        raise HTTPException(status_code=400, detail="Subject and message are required")
        
    conversation = SupportConversation(
        user_id=current_user.id,
        subject=payload.subject.strip(),
        status="OPEN"
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    
    message = SupportMessage(
        conversation_id=conversation.id,
        sender_id=current_user.id,
        sender_role="USER",
        content=payload.message.strip()
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    db.refresh(conversation)

    # Broadcast to admins
    background_tasks.add_task(
        manager.broadcast_to_admins,
        "support_conversation_created",
        {
            "conversation_id": conversation.id,
            "user_id": current_user.id,
            "subject": conversation.subject
        }
    )
    
    return conversation

@router.get("/conversations/{conversation_id}", response_model=SupportConversationResponse)
def get_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conversation = db.query(SupportConversation).filter(
        SupportConversation.id == conversation_id,
        SupportConversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
        
    return conversation

@router.post("/conversations/{conversation_id}/messages", response_model=SupportMessageResponse)
def send_message(
    conversation_id: int,
    payload: SupportMessageCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conversation = db.query(SupportConversation).filter(
        SupportConversation.id == conversation_id,
        SupportConversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
        
    if conversation.status == "CLOSED":
        raise HTTPException(status_code=400, detail="Conversation is closed")
        
    if not payload.content.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
        
    message = SupportMessage(
        conversation_id=conversation.id,
        sender_id=current_user.id,
        sender_role="USER",
        content=payload.content.strip()
    )
    db.add(message)
    
    conversation.last_message_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(message)
    
    background_tasks.add_task(
        manager.broadcast_to_admins,
        "support_message_created",
        {
            "conversation_id": conversation.id,
            "user_id": current_user.id
        }
    )
    
    return message

@router.post("/conversations/{conversation_id}/read")
def mark_conversation_read(
    conversation_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conversation = db.query(SupportConversation).filter(
        SupportConversation.id == conversation_id,
        SupportConversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
        
    unread_messages = db.query(SupportMessage).filter(
        SupportMessage.conversation_id == conversation.id,
        SupportMessage.sender_role == "ADMIN",
        SupportMessage.read_at.is_(None)
    ).all()
    
    now = datetime.now(timezone.utc)
    for msg in unread_messages:
        msg.read_at = now
        
    if unread_messages:
        db.commit()
        background_tasks.add_task(
            manager.broadcast_to_user,
            conversation.user_id,
            "support_messages_read",
            {
                "conversation_id": conversation.id,
            }
        )
        
    return {"status": "ok"}

@router.websocket("/ws")
async def support_websocket_endpoint(
    websocket: WebSocket,
    token: str,
    db: Session = Depends(get_db)
):
    # Verify token manually as depends inside websocket is complex
    from app.auth.jwt_handler import SECRET_KEY, ALGORITHM
    from jose import JWTError, jwt
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        if not email:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
            
        user = db.query(User).filter(User.email == email).first()
        if not user:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
            
        if user.role == "admin":
            await manager.connect_admin(websocket)
            try:
                while True:
                    await websocket.receive_text() # keep connection alive
            except WebSocketDisconnect:
                manager.disconnect_admin(websocket)
        else:
            await manager.connect_user(websocket, user.id)
            try:
                while True:
                    await websocket.receive_text() # keep connection alive
            except WebSocketDisconnect:
                manager.disconnect_user(websocket, user.id)
                
    except JWTError:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
