from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.rag.ask import answer_question
from app.schemas import AskRequest, AskResponse

router = APIRouter(prefix="/ask", tags=["ask"])


@router.post("", response_model=AskResponse, summary="RAG + SQL answer with citations")
def ask(req: AskRequest, db: Session = Depends(get_db)):
    return answer_question(req.question, db)
