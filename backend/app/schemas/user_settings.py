from pydantic import BaseModel

class UserSettingsBase(BaseModel):
    dark_mode: bool = False

class UserSettingsUpdate(BaseModel):
    dark_mode: bool

class UserSettingsResponse(UserSettingsBase):
    pass
