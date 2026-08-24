from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class DocumentResponse(BaseModel):
    id: int
    filename: str
    original_filename: str
    file_path: str
    file_size: int
    content_type: str
    text_file_path: Optional[str] = None
    page_count: Optional[int] = None
    extraction_status: str
    extraction_progress: int
    uploaded_at: datetime
    user_id: int

    model_config = ConfigDict(from_attributes=True)
