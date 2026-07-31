from fastapi import Depends, FastAPI

from app.api.auth import router as auth_router
from app.api.documents import router as documents_router
from app.auth.dependencies import get_current_user
from app.models.user import User

app = FastAPI(
    title="AI Labour Law Compliance API",
    version="1.0.0"
)

app.include_router(auth_router)
app.include_router(documents_router)


@app.get("/")
def root():
    return {
        "message": "AI Labour Law Backend is running"
    }


@app.get("/me")
def get_me(
    current_user: User = Depends(get_current_user)
):
    return {
        "id": current_user.id,
        "full_name": current_user.full_name,
        "email": current_user.email
    }