"""Decide what a question needs: policy retrieval, a SQL metric, or both.

Transparent heuristics (not an LLM) so the routing is explainable in the demo.
Also extracts the severity filter and time window from the question.
"""
import re

SQL_TRIGGERS = [
    "did we meet", "how many", "average", "avg", "median", "count",
    "rate", "percentage", "percent", "last week", "last month",
    "this week", "metric", "trend", "breach", "met the", "missed",
]
RETRIEVAL_TRIGGERS = [
    "policy", "target", "sla", "what is", "what's", "define", "definition",
    "procedure", "escalation", "clause", "handbook", "citation", "according to",
    "acknowledgement", "acknowledgment", "should", "required",
]

SEV_RE = re.compile(r"\bSev-\d\b", re.IGNORECASE)


def extract_severity(normalized_question: str) -> str | None:
    m = SEV_RE.search(normalized_question)
    return m.group(0).replace("sev", "Sev").replace("SEV", "Sev") if m else None


def extract_window(question: str) -> str | None:
    q = question.lower()
    for w in ["last week", "last month", "last day", "yesterday", "this week"]:
        if w in q:
            return "last week" if w == "this week" else w
    return None


def route(normalized_question: str) -> dict[str, bool]:
    q = normalized_question.lower()
    needs_sql = any(t in q for t in SQL_TRIGGERS)
    needs_retrieval = any(t in q for t in RETRIEVAL_TRIGGERS)
    # Default to retrieval if nothing matched, so we never answer blind.
    if not needs_sql and not needs_retrieval:
        needs_retrieval = True
    return {"needs_sql": needs_sql, "needs_retrieval": needs_retrieval}
