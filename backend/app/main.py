from contextlib import asynccontextmanager
from fastapi import FastAPI, File, HTTPException, UploadFile
from app.db import get_connection, init_db
from app.schemas import (
    AskRequest,
    AskResponse,
    DocumentItem,
    DocumentUploadResponse,
    ExtractRequest,
    ExtractResponse,
)
from app.services.embeddings import get_embeddings
from app.services.extractor import extract_structured_data
from app.services.parser import extract_and_chunk_pdf
from app.services.rag import ask_documents


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="DocuSense API",
    description="Plateforme RAG avec citations et extraction JSON structurée",
    version="0.4.0",
    lifespan=lifespan,
)


@app.get("/health")
def health_check():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT extname FROM pg_extension WHERE extname = 'vector';")
            has_vector = cur.fetchone() is not None
    return {"status": "ok", "database": "connected", "pgvector": has_vector}


@app.post("/documents/upload", response_model=DocumentUploadResponse)
async def upload_document(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Seuls les fichiers PDF sont acceptés.")

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Le fichier PDF est vide.")

    try:
        page_count, chunks = extract_and_chunk_pdf(file_bytes)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Impossible de lire le PDF : {exc}") from exc

    if not chunks:
        raise HTTPException(
            status_code=422,
            detail="Aucun texte extractible trouvé dans ce PDF (document scanné sans OCR ?).",
        )

    try:
        embeddings = get_embeddings([chunk.content for chunk in chunks])
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Erreur embeddings : {exc}") from exc

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO documents (filename, page_count)
                VALUES (%s, %s)
                RETURNING id;
                """,
                (file.filename, page_count),
            )
            document_id = cur.fetchone()[0]

            rows = [
                (document_id, chunk.page_number, chunk.chunk_index, chunk.content, emb)
                for chunk, emb in zip(chunks, embeddings)
            ]
            cur.executemany(
                """
                INSERT INTO document_chunks (document_id, page_number, chunk_index, content, embedding)
                VALUES (%s, %s, %s, %s, %s);
                """,
                rows,
            )
        conn.commit()

    return DocumentUploadResponse(
        id=document_id,
        filename=file.filename,
        page_count=page_count,
        chunk_count=len(chunks),
        message="Document indexé avec succès.",
    )


@app.get("/documents", response_model=list[DocumentItem])
def list_documents():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT d.id, d.filename, d.page_count, COUNT(c.id) AS chunk_count, d.created_at
                FROM documents d
                LEFT JOIN document_chunks c ON c.document_id = d.id
                GROUP BY d.id
                ORDER BY d.created_at DESC;
                """
            )
            records = cur.fetchall()

    return [
        DocumentItem(
            id=row[0],
            filename=row[1],
            page_count=row[2],
            chunk_count=row[3],
            created_at=row[4],
        )
        for row in records
    ]


@app.delete("/documents/{document_id}")
def delete_document(document_id: int):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM documents WHERE id = %s RETURNING id;", (document_id,))
            deleted = cur.fetchone()
        conn.commit()

    if not deleted:
        raise HTTPException(status_code=404, detail="Document introuvable.")

    return {"status": "deleted", "id": document_id}


@app.post("/ask", response_model=AskResponse)
def ask_endpoint(payload: AskRequest):
    try:
        return ask_documents(
            question=payload.question,
            top_k=payload.top_k,
            document_id=payload.document_id,
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Erreur RAG / Ollama : {exc}") from exc


@app.post("/extract", response_model=ExtractResponse)
def extract_endpoint(payload: ExtractRequest):
    try:
        return extract_structured_data(
            document_id=payload.document_id,
            max_chars=payload.max_chars,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Erreur extraction / Ollama : {exc}") from exc
