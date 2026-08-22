from datetime import datetime, date

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserCreate(BaseModel):
    full_name: str
    username: str = Field(..., min_length=3, max_length=20, pattern="^[A-Za-z0-9_]+$")
    email: EmailStr
    dob: date | None = None
    password: str

    @field_validator("dob")
    @classmethod
    def check_dob(cls, v: date | None) -> date | None:
        if v:
            if v > datetime.today().date():
                raise ValueError("Date of birth cannot be in the future.")
        return v


class UserResponse(BaseModel):
    id: int
    full_name: str
    username: str | None
    email: EmailStr
    dob: date | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=4)


class ForgotUsernameRequest(BaseModel):
    email: EmailStr


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str