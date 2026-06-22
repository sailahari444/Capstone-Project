"""Lazy-loaded embedding model. Encodes text to normalized vectors so that
cosine similarity can be used directly for retrieval.
"""
from functools import lru_cache

from app.config import settings


@lru_cache(maxsize=1)
def _model():
    # Imported lazily so the rest of the app starts fast and works in tests.
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(settings.embed_model)


def embed(texts: list[str]) -> list[list[float]]:
    model = _model()
    vectors = model.encode(
        texts, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False
    )
    return [v.tolist() for v in vectors]


def embed_one(text: str) -> list[float]:
    return embed([text])[0]
