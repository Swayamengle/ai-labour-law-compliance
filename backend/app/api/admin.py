from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.auth.dependencies import get_db, get_current_user, get_admin_user
from app.models.user import User
from app.models.chat import Chat
from app.models.document import Document

router = APIRouter(
    prefix="/admin",
    tags=["Admin"]
)

@router.get("/users")
def get_all_users(
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    users = db.query(User).all()
    result = []
    for user in users:
        chat_count = db.query(func.count(Chat.id)).filter(Chat.user_id == user.id).scalar() or 0
        doc_count = db.query(func.count(Document.id)).filter(Document.user_id == user.id).scalar() or 0
        
        result.append({
            "id": user.id,
            "full_name": user.full_name,
            "username": user.username,
            "email": user.email,
            "created_at": user.created_at,
            "dob": user.dob,
            "role": user.role,
            "chat_count": chat_count,
            "document_count": doc_count
        })
    return result

from pydantic import BaseModel, Field
import re
from sqlalchemy.exc import IntegrityError

class UpdateUsernameRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=20, pattern="^[A-Za-z0-9_]+$")

@router.put("/users/{user_id}/username")
def update_user_username(
    user_id: int,
    payload: UpdateUsernameRequest,
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    try:
        user.username = payload.username
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Username already taken")
        
    return {"message": "Username updated successfully"}

@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    if user_id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own account."
        )
        
    from app.services.admin_service import delete_user_account
    delete_user_account(db, user_id)
    
    return {"message": "User account permanently deleted"}
