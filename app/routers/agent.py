from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.rag.agent import CopilotAgent
from app.schemas import AskRequest, AskResponse

router = APIRouter(prefix="/agent", tags=["agent"])


@router.post("", response_model=AskResponse, summary="Agent interface for hybrid RAG + SQL answers")
def agent(req: AskRequest, db: Session = Depends(get_db)) -> AskResponse:
    """Dispatch the question through the CopilotAgent."""
    copilot = CopilotAgent(db)
    return copilot.ask(req.question)
