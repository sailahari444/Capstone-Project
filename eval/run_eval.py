"""Mini evaluation harness over eval_set.jsonl.

Expected (flexible) per-line shape — handled keys:
  {"question": "...", "expected_evidence": "Incident_Management_Policy.pdf",
   "expected_intent": "ack_time_metrics"}
Other accepted keys: "query"/"q" for question, "expected_doc"/"evidence" for
evidence, "intent" for intent.

Metrics reported:
  - retrieval_hit: did any retrieved citation come from the expected doc?
  - intent_match: did routing produce the expected intent (sql vs retrieval)?
Run with the backend dependencies importable (same venv).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import settings  # noqa: E402
from app.db import SessionLocal  # noqa: E402
from app.rag.ask import answer_question  # noqa: E402


def _field(d: dict, *keys):
    for k in keys:
        if k in d and d[k]:
            return d[k]
    return None


def main():
    path = os.path.join(settings.data_dir, "eval_set.jsonl")
    if not os.path.exists(path):
        print(f"eval_set.jsonl not found at {path}")
        return

    db = SessionLocal()
    total = retr_hits = intent_hits = 0
    try:
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            case = json.loads(line)
            question = _field(case, "question", "query", "q")
            exp_doc = _field(case, "expected_evidence", "expected_doc", "evidence")
            exp_intent = _field(case, "expected_intent", "intent")
            if not question:
                continue
            total += 1

            resp = answer_question(question, db)

            hit = exp_doc and any(
                str(exp_doc).lower() in c.filename.lower() for c in resp.citations
            )
            retr_hits += 1 if hit else 0

            if exp_intent:
                got_sql = resp.sql_evidence is not None
                want_sql = "sql" in str(exp_intent).lower() or "metric" in str(exp_intent).lower()
                intent_hits += 1 if got_sql == want_sql else 0

            print(
                f"[{'OK ' if hit else '   '}] {question[:70]!r} "
                f"conf={resp.confidence} route={resp.route}"
            )
    finally:
        db.close()

    if total:
        print(f"\nCases: {total}")
        print(f"Retrieval hit rate: {retr_hits}/{total} = {retr_hits/total:.0%}")
        print(f"Intent match rate:  {intent_hits}/{total} = {intent_hits/total:.0%}")


if __name__ == "__main__":
    main()
