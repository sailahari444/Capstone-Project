"""Agent abstraction for the hybrid copilot.

This module wraps the existing RAG + SQL ask flow so the agent can be extended
later with additional behavior, memory, or multi-step orchestration.
"""
from sqlalchemy.orm import Session

from app.rag.ask import answer_question
from app.schemas import AskResponse


class CopilotAgent:
    def __init__(self, db: Session) -> None:
        self.db = db

    def ask(self, question: str) -> AskResponse:
        """Answer a user question using the existing hybrid RAG + SQL pipeline."""
        return answer_question(question, self.db)
