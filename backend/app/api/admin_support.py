from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
from sqlalchemy import desc, func

from app.auth.dependencies import get_db, get_admin_user
from app.models.user import User
from app.models.support import SupportConversation, SupportMessage
from app.schemas.support import (
    SupportConversationResponse,
    SupportConversationListResponse,
    SupportMessageCreate,
    SupportMessageResponse,
    AdminSupportUserListResponse
)
from app.services.support_websocket import manager
from datetime import datetime, timezone

router = APIRouter(
    prefix="/admin/support",
    tags=["Admin Support"]
)

@router.get("/users", response_model=List[AdminSupportUserListResponse])
def get_users_with_support(
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    users_with_conversations = db.query(User).join(SupportConversation).distinct().all()
    
    result = []
    for user in users_with_conversations:
        unread_count = db.query(SupportMessage).join(SupportConversation).filter(
            SupportConversation.user_id == user.id,
            SupportMessage.sender_role == "USER",
            SupportMessage.read_at.is_(None)
        ).count()
        
        last_conv = db.query(SupportConversation).filter(
            SupportConversation.user_id == user.id
        ).order_by(desc(SupportConversation.last_message_at)).first()
        
        result.append({
            "user_id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "unread_count": unread_count,
            "last_activity_at": last_conv.last_message_at if last_conv else None
        })
    return result

@router.get("/conversations/user/{user_id}", response_model=List[SupportConversationListResponse])
def get_user_conversations(
    user_id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    conversations = db.query(SupportConversation).filter(SupportConversation.user_id == user_id).order_by(desc(SupportConversation.last_message_at)).all()
    
    result = []
    for conv in conversations:
        unread_count = db.query(SupportMessage).filter(
            SupportMessage.conversation_id == conv.id,
            SupportMessage.sender_role == "USER",
            SupportMessage.read_at.is_(None)
        ).count()
        
        last_message = db.query(SupportMessage).filter(
            SupportMessage.conversation_id == conv.id
        ).order_by(desc(SupportMessage.created_at)).first()
        
        preview = last_message.content[:100] + ("..." if len(last_message.content) > 100 else "") if last_message else None
        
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

@router.get("/conversations/{conversation_id}", response_model=SupportConversationResponse)
def get_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    conversation = db.query(SupportConversation).filter(SupportConversation.id == conversation_id).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
        
    return conversation

@router.post("/conversations/{conversation_id}/messages", response_model=SupportMessageResponse)
def send_admin_message(
    conversation_id: int,
    payload: SupportMessageCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    conversation = db.query(SupportConversation).filter(SupportConversation.id == conversation_id).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
        
    if conversation.status == "CLOSED":
        raise HTTPException(status_code=400, detail="Conversation is closed")
        
    if not payload.content.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
        
    message = SupportMessage(
        conversation_id=conversation.id,
        sender_id=admin_user.id,
        sender_role="ADMIN",
        content=payload.content.strip()
    )
    db.add(message)
    
    conversation.last_message_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(message)
    
    background_tasks.add_task(
        manager.broadcast_to_user,
        conversation.user_id,
        "support_message_created",
        {
            "conversation_id": conversation.id,
        }
    )
    
    return message

@router.post("/conversations/{conversation_id}/read")
def mark_user_messages_read(
    conversation_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    conversation = db.query(SupportConversation).filter(SupportConversation.id == conversation_id).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
        
    unread_messages = db.query(SupportMessage).filter(
        SupportMessage.conversation_id == conversation.id,
        SupportMessage.sender_role == "USER",
        SupportMessage.read_at.is_(None)
    ).all()
    
    now = datetime.now(timezone.utc)
    for msg in unread_messages:
        msg.read_at = now
        
    if unread_messages:
        db.commit()
        background_tasks.add_task(
            manager.broadcast_to_admins,
            "support_messages_read",
            {
                "conversation_id": conversation.id,
                "user_id": conversation.user_id
            }
        )
        
    return {"status": "ok"}

@router.post("/conversations/{conversation_id}/close")
def close_conversation(
    conversation_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    conversation = db.query(SupportConversation).filter(SupportConversation.id == conversation_id).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
        
    if conversation.status == "CLOSED":
        return {"status": "already closed"}
        
    conversation.status = "CLOSED"
    db.commit()
    
    background_tasks.add_task(
        manager.broadcast_to_user,
        conversation.user_id,
        "support_conversation_closed",
        {
            "conversation_id": conversation.id,
        }
    )
    
    return {"status": "closed"}

@router.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    conversation = db.query(SupportConversation).filter(SupportConversation.id == conversation_id).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
        
    user_id = conversation.user_id
    db.delete(conversation)
    db.commit()
    
    background_tasks.add_task(
        manager.broadcast_to_user,
        user_id,
        "support_conversation_deleted",
        {
            "conversation_id": conversation_id,
        }
    )
    
    return {"status": "deleted"}
