"""Load incidents.csv into the `incidents` table.

The loader is tolerant: it maps several common column-name variants to our
schema, normalizes severity values (sev1/p1/critical -> "Sev-1"), and derives
time_to_ack_mins from timestamps when that column is absent.

If your CSV uses different headers, edit COLUMN_ALIASES below — that's the only
place that needs to change.
"""
from typing import Optional

import pandas as pd
from dateutil import parser as dtparser
from sqlalchemy.orm import Session

from app.models import Incident

# canonical_field -> list of accepted CSV header names (lowercased)
COLUMN_ALIASES = {
    "incident_id": ["incident_id", "id", "ticket_id", "incident", "case_id"],
    "severity": ["severity", "sev", "priority", "sev_level"],
    "title": ["title", "summary", "subject", "description"],
    "status": ["status", "state"],
    "opened_at": ["opened_at", "created_at", "open_time", "reported_at", "start_time"],
    "acknowledged_at": ["acknowledged_at", "acked_at", "ack_time", "ack_at"],
    "resolved_at": ["resolved_at", "closed_at", "resolve_time", "end_time"],
    "time_to_ack_mins": ["time_to_ack_mins", "ack_mins", "ttack_mins", "time_to_ack"],
    "time_to_resolve_mins": ["time_to_resolve_mins", "resolve_mins", "ttr_mins"],
}

SEVERITY_MAP = {
    "sev1": "Sev-1", "sev-1": "Sev-1", "p1": "Sev-1", "1": "Sev-1",
    "critical": "Sev-1", "s1": "Sev-1",
    "sev2": "Sev-2", "sev-2": "Sev-2", "p2": "Sev-2", "2": "Sev-2",
    "high": "Sev-2", "s2": "Sev-2",
    "sev3": "Sev-3", "sev-3": "Sev-3", "p3": "Sev-3", "3": "Sev-3",
    "medium": "Sev-3", "s3": "Sev-3",
    "sev4": "Sev-4", "sev-4": "Sev-4", "p4": "Sev-4", "4": "Sev-4",
    "low": "Sev-4", "s4": "Sev-4",
}


def _resolve_columns(df: pd.DataFrame) -> dict[str, str]:
    lower = {c.lower().strip(): c for c in df.columns}
    mapping: dict[str, str] = {}
    for field, aliases in COLUMN_ALIASES.items():
        for a in aliases:
            if a in lower:
                mapping[field] = lower[a]
                break
    return mapping


def _norm_sev(value) -> Optional[str]:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    key = str(value).strip().lower().replace(" ", "")
    return SEVERITY_MAP.get(key, str(value).strip())


def _parse_dt(value):
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    try:
        return dtparser.parse(str(value))
    except (ValueError, OverflowError):
        return None


def load_incidents(path: str, db: Session) -> int:
    df = pd.read_csv(path)
    cols = _resolve_columns(df)

    # Wipe existing rows so re-ingest is idempotent.
    db.query(Incident).delete()

    count = 0
    for _, row in df.iterrows():
        def get(field):
            return row[cols[field]] if field in cols else None

        opened = _parse_dt(get("opened_at"))
        acked = _parse_dt(get("acknowledged_at"))
        resolved = _parse_dt(get("resolved_at"))

        ttack = get("time_to_ack_mins")
        if (ttack is None or pd.isna(ttack)) and opened and acked:
            ttack = (acked - opened).total_seconds() / 60.0
        ttres = get("time_to_resolve_mins")
        if (ttres is None or pd.isna(ttres)) and opened and resolved:
            ttres = (resolved - opened).total_seconds() / 60.0

        inc = Incident(
            incident_id=str(get("incident_id")) if "incident_id" in cols else None,
            severity=_norm_sev(get("severity")),
            title=str(get("title")) if "title" in cols else None,
            status=str(get("status")) if "status" in cols else None,
            opened_at=opened,
            acknowledged_at=acked,
            resolved_at=resolved,
            time_to_ack_mins=float(ttack) if ttack is not None and not pd.isna(ttack) else None,
            time_to_resolve_mins=float(ttres) if ttres is not None and not pd.isna(ttres) else None,
        )
        db.add(inc)
        count += 1

    db.commit()
    return count
