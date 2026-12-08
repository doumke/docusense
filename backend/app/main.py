from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.db import get_connection, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="DocuSense API",
    description="Plateforme RAG avec citations et extraction JSON structurée",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health")
def health_check():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT extname FROM pg_extension WHERE extname = 'vector';")
            has_vector = cur.fetchone() is not None
    return {"status": "ok", "database": "connected", "pgvector": has_vector}
