from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.auth.dependencies import get_db, get_current_user
from app.models.user import User
from app.models.chat import Chat
from app.models.document import Document

router = APIRouter(
    prefix="/admin",
    tags=["Admin"]
)

def verify_is_developer(current_user: User = Depends(get_current_user)):
    if current_user.email != "swayam.mengle@gmail.com":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access the admin dashboard."
        )
    return current_user

@router.get("/users")
def get_all_users(
    db: Session = Depends(get_db),
    admin_user: User = Depends(verify_is_developer)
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
            "chat_count": chat_count,
            "document_count": doc_count
        })
    return result
