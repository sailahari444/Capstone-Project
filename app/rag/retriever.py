"""Vector retrieval over the chunks table using pgvector cosine distance.

We store normalized embeddings, so cosine_similarity = 1 - cosine_distance.
The `<=>` operator returns cosine distance when the column is a vector.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.ingest.embedder import embed_one
from app.models import Chunk
from app.schemas import Citation


def retrieve(query: str, db: Session, top_k: int | None = None) -> list[Citation]:
    top_k = top_k or settings.top_k
    qvec = embed_one(query)

    distance = Chunk.embedding.cosine_distance(qvec).label("distance")
    rows = db.execute(
        select(Chunk, distance).order_by(distance).limit(top_k)
    ).all()

    results: list[Citation] = []
    for chunk, dist in rows:
        results.append(
            Citation(
                filename=chunk.filename,
                page=chunk.page,
                para_idx=chunk.para_idx,
                score=round(1.0 - float(dist), 4),
                text=chunk.text,
            )
        )
    return results
