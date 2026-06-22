"""Convert a generic Kaggle ticket/incident dataset into the repo's incidents.csv schema."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Any

import pandas as pd
from dateutil import parser as dtparser

COLUMN_ALIASES = {
    "incident_id": ["incident_id", "id", "ticket_id", "incident", "case_id", "request_id"],
    "severity": ["severity", "sev", "priority", "sev_level", "priority_level", "urgency"],
    "title": ["title", "summary", "subject", "description", "issue", "ticket_title"],
    "status": ["status", "state", "incident_status", "ticket_status"],
    "opened_at": ["opened_at", "created_at", "open_time", "reported_at", "start_time", "createddate"],
    "acknowledged_at": ["acknowledged_at", "acked_at", "ack_time", "ack_at", "first_response_at", "responded_at"],
    "resolved_at": ["resolved_at", "closed_at", "resolve_time", "end_time", "resolved_at", "closed_date"],
    "time_to_ack_mins": ["time_to_ack_mins", "ack_mins", "ttack_mins", "time_to_ack", "response_time_mins", "first_response_minutes"],
    "time_to_resolve_mins": ["time_to_resolve_mins", "resolve_mins", "ttr_mins", "resolution_time_mins", "time_to_resolution"],
}

SEVERITY_MAP = {
    "sev1": "Sev-1", "sev-1": "Sev-1", "p1": "Sev-1", "1": "Sev-1", "critical": "Sev-1", "s1": "Sev-1",
    "sev2": "Sev-2", "sev-2": "Sev-2", "p2": "Sev-2", "2": "Sev-2", "high": "Sev-2", "s2": "Sev-2",
    "sev3": "Sev-3", "sev-3": "Sev-3", "p3": "Sev-3", "3": "Sev-3", "medium": "Sev-3", "s3": "Sev-3",
    "sev4": "Sev-4", "sev-4": "Sev-4", "p4": "Sev-4", "4": "Sev-4", "low": "Sev-4", "s4": "Sev-4",
}

OUTPUT_COLUMNS = [
    "incident_id",
    "severity",
    "title",
    "status",
    "opened_at",
    "acknowledged_at",
    "resolved_at",
    "time_to_ack_mins",
    "time_to_resolve_mins",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert a Kaggle ticket dataset into incidents.csv for this project."
    )
    parser.add_argument("--input", required=True, help="Input CSV or Excel file")
    parser.add_argument("--output", default="data/incidents.csv", help="Output incidents.csv path")
    parser.add_argument("--sep", default=",", help="CSV delimiter for input files")
    parser.add_argument("--sheet", default=None, help="Excel sheet name if input is .xlsx/.xls")
    parser.add_argument("--preview", action="store_true", help="Show detected columns only and exit")
    return parser.parse_args()


def lower_keys(columns: list[str]) -> dict[str, str]:
    return {col.strip().lower(): col for col in columns}


def resolve_columns(columns: list[str]) -> dict[str, str]:
    lower = lower_keys(columns)
    mapping: dict[str, str] = {}
    for field, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias.lower() in lower:
                mapping[field] = lower[alias.lower()]
                break
    return mapping


def normalize_severity(value: Any) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    key = str(value).strip().lower().replace(" ", "")
    return SEVERITY_MAP.get(key, str(value).strip())


def parse_datetime(value: Any) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    try:
        dt = dtparser.parse(str(value))
        return dt.isoformat(sep=" ", timespec="seconds")
    except (ValueError, OverflowError):
        return None


def numeric_value(value: Any) -> float | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def build_row(row: pd.Series, cols: dict[str, str]) -> dict[str, Any]:
    def get(field: str) -> Any:
        return row[cols[field]] if field in cols else None

    opened = parse_datetime(get("opened_at"))
    acked = parse_datetime(get("acknowledged_at"))
    resolved = parse_datetime(get("resolved_at"))

    ttack = numeric_value(get("time_to_ack_mins"))
    if ttack is None and opened and acked:
        try:
            ttack = (pd.to_datetime(acked) - pd.to_datetime(opened)).total_seconds() / 60.0
        except Exception:
            ttack = None

    ttres = numeric_value(get("time_to_resolve_mins"))
    if ttres is None and opened and resolved:
        try:
            ttres = (pd.to_datetime(resolved) - pd.to_datetime(opened)).total_seconds() / 60.0
        except Exception:
            ttres = None

    return {
        "incident_id": str(get("incident_id")) if "incident_id" in cols else None,
        "severity": normalize_severity(get("severity")),
        "title": str(get("title")) if "title" in cols else None,
        "status": str(get("status")) if "status" in cols else None,
        "opened_at": opened,
        "acknowledged_at": acked,
        "resolved_at": resolved,
        "time_to_ack_mins": ttack,
        "time_to_resolve_mins": ttres,
    }


def main() -> None:
    args = parse_args()
    path = Path(args.input)

    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")

    if path.suffix.lower() in {".xlsx", ".xls"}:
        df = pd.read_excel(path, sheet_name=args.sheet)
    else:
        df = pd.read_csv(path, sep=args.sep)

    mapping = resolve_columns(list(df.columns))
    print("Detected column mapping:")
    for canonical, source in mapping.items():
        print(f"  {canonical}: {source}")

    missing = [field for field in ("opened_at",) if field not in mapping]
    if missing:
        print("\nWarning: the input file is missing required columns for:", missing)
        print("You will need at least an open/created timestamp column in the dataset.")

    if args.preview:
        print("\nPreview only; no output was written.")
        return

    rows = [build_row(row, mapping) for _, row in df.iterrows()]
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

    print(f"Wrote {len(rows)} rows to {output_path}")


if __name__ == "__main__":
    main()
