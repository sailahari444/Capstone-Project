from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.rag.lexicon import normalize
from app.rag.retriever import retrieve
from app.schemas import SearchResponse

router = APIRouter(prefix="/search", tags=["search"])


@router.get("", response_model=SearchResponse, summary="Vector search over chunks")
def search(
    q: str = Query(..., description="Search query"),
    k: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),
):
    normalized = normalize(q)
    results = retrieve(normalized, db, top_k=k)
    return SearchResponse(query=q, normalized_query=normalized, results=results)
