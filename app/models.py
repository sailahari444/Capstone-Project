from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from app.config import settings
from app.db import Base


class Document(Base):
    """One ingested source file (a PDF). Also stores the raw extracted JSON."""

    __tablename__ = "documents"

    id = Column(Integer, primary_key=True)
    filename = Column(String, nullable=False)
    doc_type = Column(String, default="pdf")
    raw_json = Column(JSONB)  # raw extraction: pages -> blocks
    created_at = Column(DateTime, default=datetime.utcnow)

    chunks = relationship("Chunk", back_populates="document", cascade="all, delete-orphan")


class Chunk(Base):
    """A retrievable text chunk with full provenance back to doc/page/paragraph."""

    __tablename__ = "chunks"

    id = Column(Integer, primary_key=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"))
    filename = Column(String, nullable=False)  # denormalized for easy citation
    page = Column(Integer, nullable=False)
    para_idx = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)
    embedding = Column(Vector(settings.embed_dim))

    document = relationship("Document", back_populates="chunks")


class Incident(Base):
    """The structured 'business records' loaded from incidents.csv. CRUD target."""

    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True)  # surrogate key
    incident_id = Column(String, index=True)  # original id from CSV if present
    severity = Column(String, index=True)  # normalized e.g. "Sev-1"
    title = Column(String)
    status = Column(String)
    opened_at = Column(DateTime, index=True)
    acknowledged_at = Column(DateTime)
    resolved_at = Column(DateTime)
    time_to_ack_mins = Column(Float)
    time_to_resolve_mins = Column(Float)
