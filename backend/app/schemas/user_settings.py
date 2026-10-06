from typing import Optional
from pydantic import BaseModel

class UserSettingsBase(BaseModel):
    dark_mode: bool = False
    preferred_language: str = "en"

class UserSettingsUpdate(BaseModel):
    dark_mode: Optional[bool] = None
    preferred_language: Optional[str] = None

class UserSettingsResponse(UserSettingsBase):
    pass
