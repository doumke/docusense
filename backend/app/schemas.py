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


class ExtractRequest(BaseModel):
    document_id: int = Field(..., ge=1, description="ID du document à analyser")
    max_chars: int = Field(default=12000, ge=1000, le=30000, description="Taille maximale du texte envoyé au LLM")


class ExtractedDocumentData(BaseModel):
    title: str = Field(..., description="Titre exact ou déduit du document")
    document_type: str = Field(..., description="Type de document (article scientifique, rapport, contrat, CV, etc.)")
    language: str = Field(..., description="Langue principale du document")
    summary: str = Field(..., description="Résumé concis en 2 à 4 phrases")
    key_points: list[str] = Field(..., description="3 à 6 points clés ou contributions principales")
    entities: list[str] = Field(..., description="Auteurs, organisations, modèles ou technologies cités")
    key_metrics: list[str] = Field(..., description="Chiffres, pourcentages ou résultats quantitatifs clés")


class ExtractResponse(BaseModel):
    document_id: int
    filename: str
    page_count: int
    data: ExtractedDocumentData
    extraction_ms: float
    model: str
