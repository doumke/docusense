import os
import time
import httpx
from app.db import get_connection
from app.schemas import ExtractedDocumentData

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral")

EXTRACTION_SYSTEM_PROMPT = (
    "Tu es un moteur d'extraction d'informations documentaires précis. "
    "Analyse le contenu du document fourni et remplis strictement le schéma JSON demandé. "
    "Ne rien inventer : si aucune métrique quantitative n'est présente, renvoie une liste vide pour key_metrics. "
    "Rédige le résumé et les points clés en français."
)


def extract_structured_data(document_id: int, max_chars: int = 12000) -> dict:
    t0 = time.perf_counter()

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, filename, page_count FROM documents WHERE id = %s;",
                (document_id,),
            )
            doc = cur.fetchone()
            if not doc:
                raise LookupError(f"Document {document_id} introuvable.")

            cur.execute(
                """
                SELECT page_number, content
                FROM document_chunks
                WHERE document_id = %s
                ORDER BY page_number ASC, chunk_index ASC;
                """,
                (document_id,),
            )
            chunks = cur.fetchall()

    if not chunks:
        raise LookupError(f"Aucun texte indexé pour le document {document_id}.")

    parts = [f"[Page {page_num}] {content}" for page_num, content in chunks]
    full_text = "\n\n".join(parts)[:max_chars]

    with httpx.Client(timeout=120.0) as client:
        response = client.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "stream": False,
                "format": ExtractedDocumentData.model_json_schema(),
                "options": {"temperature": 0.0, "num_ctx": 8192},
                "messages": [
                    {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": f"Nom du fichier : {doc[1]}\n\nContenu :\n{full_text}",
                    },
                ],
            },
        )
        response.raise_for_status()
        raw_content = response.json()["message"]["content"]

    validated_data = ExtractedDocumentData.model_validate_json(raw_content)
    extraction_ms = round((time.perf_counter() - t0) * 1000, 1)

    return {
        "document_id": doc[0],
        "filename": doc[1],
        "page_count": doc[2],
        "data": validated_data,
        "extraction_ms": extraction_ms,
        "model": OLLAMA_MODEL,
    }
