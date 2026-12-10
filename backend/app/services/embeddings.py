from functools import lru_cache
from sentence_transformers import SentenceTransformer

EMBEDDING_MODEL = "BAAI/bge-m3"


@lru_cache(maxsize=1)
def _get_model() -> SentenceTransformer:
    return SentenceTransformer(EMBEDDING_MODEL)


def get_embeddings(texts: list[str], batch_size: int = 16) -> list[list[float]]:
    if not texts:
        return []

    model = _get_model()
    vectors = model.encode(
        texts,
        batch_size=batch_size,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return vectors.tolist()
