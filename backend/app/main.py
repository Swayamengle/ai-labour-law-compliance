from dotenv import load_dotenv

load_dotenv()

from fastapi import Depends, FastAPI
import logging

class EndpointFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if record.args and len(record.args) >= 3:
            req_line = record.args[2]
            # Filter out polling requests for documents to reduce log spam
            if isinstance(req_line, str) and "/documents" in req_line:
                return False
        return True

# Add filter to uvicorn access logger
logging.getLogger("uvicorn.access").addFilter(EndpointFilter())

from app.api.auth import router as auth_router
from app.api.chat import router as chat_router
from app.api.chat_document import router as chat_document_router
from app.api.message import router as message_router
from app.api.documents import router as documents_router
from app.api.search import router as search_router
from app.auth.dependencies import get_current_user
from app.models.user import User
from app.api.rag import router as rag_router
from app.api.admin import router as admin_router
from app.api.admin_kb import router as admin_kb_router
from app.api.user_settings import router as user_settings_router
from app.api.support import router as support_router
from app.api.admin_support import router as admin_support_router

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="AI Labour Law Compliance API",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow all origins for dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(chat_document_router)
app.include_router(message_router)
app.include_router(documents_router)
app.include_router(search_router)
app.include_router(rag_router)
app.include_router(admin_router)
app.include_router(admin_kb_router)
app.include_router(user_settings_router)
app.include_router(support_router)
app.include_router(admin_support_router)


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
        "email": current_user.email,
        "username": current_user.username,
        "role": current_user.role,
        "dob": current_user.dob
    }