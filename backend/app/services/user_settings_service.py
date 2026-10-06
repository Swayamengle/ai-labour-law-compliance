import logging

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.user_settings import UserSettings
from app.schemas.user_settings import UserSettingsUpdate

logger = logging.getLogger(__name__)

def get_user_settings(db: Session, current_user: User) -> UserSettings:
    """
    Return the user's settings. If they don't exist, create a default record.
    """
    settings = db.query(UserSettings).filter(UserSettings.user_id == current_user.id).first()
    
    if not settings:
        settings = UserSettings(
            user_id=current_user.id,
            dark_mode=False
        )
        try:
            db.add(settings)
            db.commit()
            db.refresh(settings)
        except Exception:
            db.rollback()
            logger.exception("Failed to create default settings for user_id=%s", current_user.id)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to initialize user settings.",
            )
            
    return settings

def update_user_settings(db: Session, current_user: User, payload: UserSettingsUpdate) -> UserSettings:
    """
    Update the authenticated user's settings.
    """
    settings = get_user_settings(db, current_user)
    
    try:
        if payload.dark_mode is not None:
            settings.dark_mode = payload.dark_mode
        if payload.preferred_language is not None:
            settings.preferred_language = payload.preferred_language
        db.commit()
        db.refresh(settings)
        
        return settings
    except Exception:
        db.rollback()
        logger.exception("Failed to update settings for user_id=%s", current_user.id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update settings.",
        )
