import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import func, or_

from app.auth.dependencies import get_db, get_current_user
from app.auth.hashing import hash_password, verify_password
from app.auth.jwt_handler import create_access_token
from app.models.user import User, PasswordResetToken
from app.schemas.user import (
    UserCreate,
    UserResponse,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    ForgotUsernameRequest,
    Token,
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201
)
def register_user(
    user: UserCreate,
    db: Session = Depends(get_db)
):
    existing_user_email = (
        db.query(User)
        .filter(func.lower(User.email) == user.email.lower())
        .first()
    )

    if existing_user_email:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )
        
    existing_user_username = (
        db.query(User)
        .filter(func.lower(User.username) == user.username.lower())
        .first()
    )

    if existing_user_username:
        raise HTTPException(
            status_code=409,
            detail="Username already taken"
        )

    new_user = User(
        full_name=user.full_name,
        username=user.username,
        email=user.email.lower(),
        dob=user.dob,
        hashed_password=hash_password(user.password)
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


@router.post(
    "/login",
    response_model=Token
)
def login_user(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    db_user = (
        db.query(User)
        .filter(
            or_(
                func.lower(User.email) == form_data.username.lower(),
                func.lower(User.username) == form_data.username.lower()
            )
        )
        .first()
    )

    if not db_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password"
        )

    if not verify_password(
        form_data.password,
        db_user.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    access_token = create_access_token(
        data={"sub": db_user.email}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


@router.post("/forgot-password", status_code=status.HTTP_200_OK)
def forgot_password(
    request: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.email == request.email).first()
    
    if user:
        token = secrets.token_urlsafe(32)
        expires = datetime.now(timezone.utc) + timedelta(hours=1)
        
        # Invalidate old tokens
        db.query(PasswordResetToken).filter(PasswordResetToken.user_id == user.id).delete()
        
        reset_token = PasswordResetToken(
            user_id=user.id,
            token=token,
            expires_at=expires
        )
        db.add(reset_token)
        db.commit()
        
        # Simulate sending email
        print(f"\n[EMAIL SIMULATION] To: {user.email}")
        print(f"[EMAIL SIMULATION] Password Reset Link: http://localhost:5173/reset-password?token={token}\n")

    return {"message": "If an account exists for this email, a password reset link has been sent."}


@router.post("/reset-password", status_code=status.HTTP_200_OK)
def reset_password(
    request: ResetPasswordRequest,
    db: Session = Depends(get_db)
):
    token_record = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token == request.token)
        .first()
    )
    
    if not token_record:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token.")
        
    # Ensure token_record.expires_at is timezone aware for comparison
    expires = token_record.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
        
    if expires < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Invalid or expired reset token.")
        
    user = db.query(User).filter(User.id == token_record.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
        
    user.hashed_password = hash_password(request.new_password)
    db.delete(token_record)
    db.commit()
    
    return {"message": "Password reset successfully."}


@router.post("/forgot-username", status_code=status.HTTP_200_OK)
def forgot_username(
    request: ForgotUsernameRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.email == request.email).first()
    
    if user and user.username:
        # Simulate sending email
        print(f"\n[EMAIL SIMULATION] To: {user.email}")
        print(f"[EMAIL SIMULATION] Your Username is: {user.username}\n")
        
    return {"message": "If an account exists for this email, your username has been sent to it."}