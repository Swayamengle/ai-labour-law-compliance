from typing import Generator

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.database.session import SessionLocal
from app.models.user import User
from app.auth.jwt_handler import SECRET_KEY, ALGORITHM
from app.core.config import DEV_MODE, DEV_USER_ID

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login",
    auto_error=False
)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if token:
        try:
            payload = jwt.decode(
                token,
                SECRET_KEY,
                algorithms=[ALGORITHM]
            )
            email = payload.get("sub")
            if email:
                user = (
                    db.query(User)
                    .filter(User.email == email)
                    .first()
                )
                if user:
                    return user
        except JWTError:
            pass # Fall through to DEV_MODE logic if enabled, or fail below

    # If no token provided, or token was invalid, fallback to DEV_MODE if enabled
    if DEV_MODE:
        user = (
            db.query(User)
            .filter(User.id == DEV_USER_ID)
            .first()
        )

        if user is None:
            raise HTTPException(
                status_code=500,
                detail=f"Development user {DEV_USER_ID} not found."
            )

        return user

    raise credentials_exception

def get_admin_user(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return current_user