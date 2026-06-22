from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db import init_db
from app.routers import agent, ask, incidents, ingest, search

app = FastAPI(
    title="Operational Policy & Metrics Copilot",
    description="Hybrid RAG + SQL copilot with traceable citations and safe refusals.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup():
    init_db()


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}


app.include_router(ingest.router)
app.include_router(search.router)
app.include_router(ask.router)
app.include_router(agent.router)
app.include_router(incidents.router)
