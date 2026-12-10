from datetime import datetime
from pydantic import BaseModel, Field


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


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, description="Question posée sur les documents")
    top_k: int = Field(default=5, ge=1, le=20, description="Nombre de passages à récupérer")
    document_id: int | None = Field(default=None, description="Filtrer sur un document précis (optionnel)")


class SourceItem(BaseModel):
    document_id: int
    filename: str
    page_number: int
    chunk_index: int
    score: float
    excerpt: str


class AskResponse(BaseModel):
    question: str
    answer: str
    sources: list[SourceItem]
    retrieval_ms: float
    generation_ms: float
    total_ms: float
    model: str
