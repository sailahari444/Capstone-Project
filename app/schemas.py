from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


# ---------- Ingest ----------
class IngestResponse(BaseModel):
    documents_ingested: list[str]
    chunks_created: int
    incidents_loaded: int
    notes: list[str] = []


# ---------- Search ----------
class Citation(BaseModel):
    filename: str
    page: int
    para_idx: int
    score: float  # cosine similarity, 0..1 (higher = closer)
    text: str


class SearchResponse(BaseModel):
    query: str
    normalized_query: str
    results: list[Citation]


# ---------- Ask ----------
class AskRequest(BaseModel):
    question: str


class SqlEvidence(BaseModel):
    intent: str
    sql: str
    params: dict[str, Any]
    result: dict[str, Any]


class AskResponse(BaseModel):
    question: str
    normalized_question: str
    refused: bool
    refusal_reason: Optional[str] = None
    answer: str
    confidence: float
    citations: list[Citation] = []
    sql_evidence: Optional[SqlEvidence] = None
    route: dict[str, bool] = {}


# ---------- Incidents CRUD ----------
class IncidentBase(BaseModel):
    incident_id: Optional[str] = None
    severity: Optional[str] = None
    title: Optional[str] = None
    status: Optional[str] = None
    opened_at: Optional[datetime] = None
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    time_to_ack_mins: Optional[float] = None
    time_to_resolve_mins: Optional[float] = None


class IncidentCreate(IncidentBase):
    pass


class IncidentUpdate(IncidentBase):
    pass


class IncidentOut(IncidentBase):
    id: int

    class Config:
        from_attributes = True
