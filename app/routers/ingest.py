import os
import shutil

from fastapi import APIRouter, Depends, UploadFile
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.ingest.pipeline import ingest_data_dir
from app.schemas import IngestResponse

router = APIRouter(prefix="/ingest", tags=["ingest"])


@router.post("", response_model=IngestResponse, summary="Ingest everything in DATA_DIR")
def ingest_all(db: Session = Depends(get_db)):
    """Process every PDF + incidents.csv currently in the data directory."""
    result = ingest_data_dir(db)
    return IngestResponse(**result)


@router.post("/upload", response_model=IngestResponse, summary="Upload files then ingest")
def upload_and_ingest(files: list[UploadFile], db: Session = Depends(get_db)):
    """Save uploaded files into DATA_DIR and run the pipeline."""
    os.makedirs(settings.data_dir, exist_ok=True)
    for f in files:
        dest = os.path.join(settings.data_dir, os.path.basename(f.filename))
        with open(dest, "wb") as out:
            shutil.copyfileobj(f.file, out)
    result = ingest_data_dir(db)
    return IngestResponse(**result)
