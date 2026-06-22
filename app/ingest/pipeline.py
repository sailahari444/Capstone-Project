"""End-to-end ingestion: PDFs -> chunks + embeddings, CSV -> incidents table."""
import os

from sqlalchemy.orm import Session

from app.config import settings
from app.ingest.chunker import chunk_paragraphs
from app.ingest.csv_loader import load_incidents
from app.ingest.embedder import embed
from app.ingest.pdf_loader import load_pdf
from app.models import Chunk, Document


def ingest_pdf(path: str, db: Session) -> int:
    filename = os.path.basename(path)
    paragraphs, raw_json = load_pdf(path)

    # Replace any prior version of this document.
    db.query(Document).filter(Document.filename == filename).delete()
    doc = Document(filename=filename, doc_type="pdf", raw_json=raw_json)
    db.add(doc)
    db.flush()  # get doc.id

    chunks = chunk_paragraphs(paragraphs)
    if chunks:
        vectors = embed([c["text"] for c in chunks])
        for c, v in zip(chunks, vectors):
            db.add(
                Chunk(
                    document_id=doc.id,
                    filename=filename,
                    page=c["page"],
                    para_idx=c["para_idx"],
                    text=c["text"],
                    embedding=v,
                )
            )
    db.commit()
    return len(chunks)


def ingest_data_dir(db: Session) -> dict:
    data_dir = settings.data_dir
    docs_done: list[str] = []
    chunks_total = 0
    notes: list[str] = []

    if not os.path.isdir(data_dir):
        return {
            "documents_ingested": [],
            "chunks_created": 0,
            "incidents_loaded": 0,
            "notes": [f"Data dir '{data_dir}' not found."],
        }

    for fn in sorted(os.listdir(data_dir)):
        full = os.path.join(data_dir, fn)
        if fn.lower().endswith(".pdf"):
            chunks_total += ingest_pdf(full, db)
            docs_done.append(fn)

    incidents_loaded = 0
    csv_path = os.path.join(data_dir, "incidents.csv")
    if os.path.exists(csv_path):
        incidents_loaded = load_incidents(csv_path, db)
    else:
        notes.append("incidents.csv not found — SQL metrics will be empty.")

    return {
        "documents_ingested": docs_done,
        "chunks_created": chunks_total,
        "incidents_loaded": incidents_loaded,
        "notes": notes,
    }
