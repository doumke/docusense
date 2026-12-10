import os
import time
import httpx
from app.db import get_connection
from app.services.embeddings import get_embeddings

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral")

SYSTEM_PROMPT = (
    "Tu es DocuSense, un assistant d'analyse documentaire rigoureux. "
    "Réponds UNIQUEMENT à partir des extraits fournis ci-dessous. "
    "Cite systématiquement tes sources entre crochets sous la forme [nom_du_fichier, p. X]. "
    "Si l'information n'est pas présente dans les extraits, dis-le clairement sans rien inventer. "
    "Réponds dans la même langue que la question."
)


def search_similar_chunks(
    question: str,
    top_k: int = 5,
    document_id: int | None = None,
) -> list[dict]:
    query_embedding = get_embeddings([question])[0]
    vector_literal = "[" + ",".join(f"{x:.8f}" for x in query_embedding) + "]"

    with get_connection() as conn:
        with conn.cursor() as cur:
            if document_id is not None:
                cur.execute(
                    """
                    SELECT
                        c.document_id,
                        d.filename,
                        c.page_number,
                        c.chunk_index,
                        c.content,
                        1 - (c.embedding <=> %s::vector) AS score
                    FROM document_chunks c
                    JOIN documents d ON d.id = c.document_id
                    WHERE c.document_id = %s
                    ORDER BY c.embedding <=> %s::vector
                    LIMIT %s;
                    """,
                    (vector_literal, document_id, vector_literal, top_k),
                )
            else:
                cur.execute(
                    """
                    SELECT
                        c.document_id,
                        d.filename,
                        c.page_number,
                        c.chunk_index,
                        c.content,
                        1 - (c.embedding <=> %s::vector) AS score
                    FROM document_chunks c
                    JOIN documents d ON d.id = c.document_id
                    ORDER BY c.embedding <=> %s::vector
                    LIMIT %s;
                    """,
                    (vector_literal, vector_literal, top_k),
                )
            rows = cur.fetchall()

    return [
        {
            "document_id": row[0],
            "filename": row[1],
            "page_number": row[2],
            "chunk_index": row[3],
            "content": row[4],
            "score": round(float(row[5]), 4),
        }
        for row in rows
    ]


def generate_answer(question: str, chunks: list[dict]) -> str:
    context_blocks = [
        f"[{c['filename']}, p. {c['page_number']}] {c['content']}"
        for c in chunks
    ]
    context_text = "\n\n---\n\n".join(context_blocks)
    user_prompt = (
        f"Extraits documentaires :\n\n{context_text}\n\n"
        f"Question : {question}\n\n"
        "Réponse sourcée :"
    )

    with httpx.Client(timeout=120.0) as client:
        response = client.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "stream": False,
                "options": {"temperature": 0.1},
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
            },
        )
        response.raise_for_status()
        data = response.json()

    return data["message"]["content"].strip()


def ask_documents(
    question: str,
    top_k: int = 5,
    document_id: int | None = None,
) -> dict:
    t0 = time.perf_counter()
    chunks = search_similar_chunks(question=question, top_k=top_k, document_id=document_id)
    t1 = time.perf_counter()

    if not chunks:
        total_ms = round((t1 - t0) * 1000, 1)
        return {
            "question": question,
            "answer": "Aucun document ou passage pertinent trouvé pour répondre à cette question.",
            "sources": [],
            "retrieval_ms": total_ms,
            "generation_ms": 0.0,
            "total_ms": total_ms,
            "model": OLLAMA_MODEL,
        }

    answer = generate_answer(question=question, chunks=chunks)
    t2 = time.perf_counter()

    sources = [
        {
            "document_id": c["document_id"],
            "filename": c["filename"],
            "page_number": c["page_number"],
            "chunk_index": c["chunk_index"],
            "score": c["score"],
            "excerpt": c["content"][:280] + ("..." if len(c["content"]) > 280 else ""),
        }
        for c in chunks
    ]

    return {
        "question": question,
        "answer": answer,
        "sources": sources,
        "retrieval_ms": round((t1 - t0) * 1000, 1),
        "generation_ms": round((t2 - t1) * 1000, 1),
        "total_ms": round((t2 - t0) * 1000, 1),
        "model": OLLAMA_MODEL,
    }
