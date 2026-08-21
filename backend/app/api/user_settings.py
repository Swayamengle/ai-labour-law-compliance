from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_db, get_current_user
from app.models.user import User
from app.schemas.user_settings import UserSettingsResponse, UserSettingsUpdate
from app.services.user_settings_service import get_user_settings, update_user_settings

router = APIRouter(prefix="/users/me/settings", tags=["settings"])

@router.get("", response_model=UserSettingsResponse)
def get_user_settings_endpoint(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_user_settings(db, current_user)

@router.patch("", response_model=UserSettingsResponse)
def update_user_settings_endpoint(
    payload: UserSettingsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return update_user_settings(db, current_user, payload)
