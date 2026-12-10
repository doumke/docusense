from datetime import datetime
from pydantic import BaseModel


class DocumentUploadResponse(BaseModel):
    id: int
    filename: str
    page_count: int
    chunk_count: int
    message: str


class DocumentItem(BaseModel):
    id: int
    filename: str
    page_count: int
    chunk_count: int
    created_at: datetime
