from pydantic import BaseModel, ConfigDict
from typing import List, Optional
from datetime import datetime

class SupportMessageBase(BaseModel):
    content: str

class SupportMessageCreate(SupportMessageBase):
    pass

class SupportMessageResponse(SupportMessageBase):
    id: int
    conversation_id: int
    sender_id: int
    sender_role: str
    created_at: datetime
    read_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class SupportConversationBase(BaseModel):
    subject: str

class SupportConversationCreate(SupportConversationBase):
    message: str

class SupportConversationResponse(SupportConversationBase):
    id: int
    user_id: int
    status: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    last_message_at: datetime
    messages: List[SupportMessageResponse] = []

    model_config = ConfigDict(from_attributes=True)

class SupportConversationListResponse(SupportConversationBase):
    id: int
    user_id: int
    status: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    last_message_at: datetime
    unread_count: int = 0
    last_message_preview: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class AdminSupportUserListResponse(BaseModel):
    user_id: int
    full_name: str
    email: str
    unread_count: int
    last_activity_at: Optional[datetime] = None
