from fastapi import APIRouter, Depends, File, UploadFile, status, BackgroundTasks
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.document import DocumentResponse
from app.services.document_service import save_upload_file

router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)


@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED
)
def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Upload an employment contract (PDF format only).
    Requires Bearer Token Authentication.
    """
    return save_upload_file(background_tasks=background_tasks, file=file, db=db, user_id=current_user.id)
