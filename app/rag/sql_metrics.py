"""Parameterized metric templates over the incidents table.

We deliberately avoid free-form text-to-SQL: a small set of vetted, parameterized
queries is more correct and demo-safe (the brief says prioritize correctness).

Time windows are computed relative to the *data clock* (the latest opened_at in
the table) rather than wall-clock now, so 'last week' reliably matches the
sample data instead of returning an empty set.
"""
from datetime import timedelta
from typing import Any, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Incident


def _data_now(db: Session):
    return db.execute(select(func.max(Incident.opened_at))).scalar()


def _window(db: Session, window: Optional[str]):
    """Return (since, until) datetimes for a named window, or (None, None)."""
    anchor = _data_now(db)
    if anchor is None or not window:
        return None, None
    window = window.lower()
    if "last week" in window or window in {"week", "7d", "last 7 days"}:
        return anchor - timedelta(days=7), anchor
    if "last month" in window or window in {"month", "30d"}:
        return anchor - timedelta(days=30), anchor
    if "last day" in window or window in {"day", "24h", "yesterday"}:
        return anchor - timedelta(days=1), anchor
    return None, None


def ack_time_metrics(
    db: Session, severity: Optional[str] = None, window: Optional[str] = None
) -> dict[str, Any]:
    """avg / median / count of time_to_ack_mins, optionally filtered."""
    since, until = _window(db, window)

    median_expr = func.percentile_cont(0.5).within_group(
        Incident.time_to_ack_mins.asc()
    )
    stmt = select(
        func.count(Incident.id).label("count"),
        func.avg(Incident.time_to_ack_mins).label("avg_mins"),
        median_expr.label("median_mins"),
    ).where(Incident.time_to_ack_mins.isnot(None))

    if severity:
        stmt = stmt.where(Incident.severity == severity)
    if since and until:
        stmt = stmt.where(Incident.opened_at >= since, Incident.opened_at <= until)

    row = db.execute(stmt).one()

    # Build a human-readable SQL string for the demo's "SQL executed" panel.
    sql_text = (
        "SELECT count(*) , avg(time_to_ack_mins), "
        "percentile_cont(0.5) WITHIN GROUP (ORDER BY time_to_ack_mins) AS median\n"
        "FROM incidents\nWHERE time_to_ack_mins IS NOT NULL"
    )
    if severity:
        sql_text += f"\n  AND severity = '{severity}'"
    if since and until:
        sql_text += (
            f"\n  AND opened_at BETWEEN '{since:%Y-%m-%d %H:%M}' "
            f"AND '{until:%Y-%m-%d %H:%M}'"
        )
    sql_text += ";"

    return {
        "intent": "ack_time_metrics",
        "sql": sql_text,
        "params": {
            "severity": severity,
            "window": window,
            "since": str(since) if since else None,
            "until": str(until) if until else None,
        },
        "result": {
            "count": int(row.count or 0),
            "avg_time_to_ack_mins": round(float(row.avg_mins), 2) if row.avg_mins is not None else None,
            "median_time_to_ack_mins": round(float(row.median_mins), 2) if row.median_mins is not None else None,
        },
    }
