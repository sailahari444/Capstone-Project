"""The /ask orchestration: safety -> normalize -> route -> (SQL + retrieval)
-> synthesize. Returns a fully structured, traceable response.
"""
from sqlalchemy.orm import Session

from app.config import settings
from app.rag import router as router_mod
from app.rag.lexicon import normalize
from app.rag.retriever import retrieve
from app.rag.safety import check_refusal
from app.rag.sql_metrics import ack_time_metrics
from app.rag.synthesizer import synthesize
from app.schemas import AskResponse, SqlEvidence


def answer_question(question: str, db: Session) -> AskResponse:
    # 1) Safety first
    refuse, reason = check_refusal(question)
    if refuse:
        return AskResponse(
            question=question,
            normalized_question=question,
            refused=True,
            refusal_reason=reason,
            answer=reason,
            confidence=0.0,
        )

    # 2) Normalize via lexicon
    normalized = normalize(question)

    # 3) Route
    route = router_mod.route(normalized)

    # 4) SQL metric (currently one intent: ack-time metrics)
    sql_evidence = None
    if route["needs_sql"]:
        severity = router_mod.extract_severity(normalized)
        window = router_mod.extract_window(question)
        metric = ack_time_metrics(db, severity=severity, window=window)
        sql_evidence = SqlEvidence(**metric)

    # 5) Retrieval
    citations = []
    if route["needs_retrieval"]:
        citations = retrieve(normalized, db, top_k=settings.top_k)

    # 6) Synthesize
    answer, confidence = synthesize(normalized, citations, sql_evidence)

    return AskResponse(
        question=question,
        normalized_question=normalized,
        refused=False,
        answer=answer,
        confidence=confidence,
        citations=citations,
        sql_evidence=sql_evidence,
        route=route,
    )
