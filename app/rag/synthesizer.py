"""Compose the final answer from retrieved chunks + optional SQL evidence.

If ANTHROPIC_API_KEY is set, Claude is asked to write a grounded answer that
cites sources as [filename p.PAGE para.PARA]. Otherwise we fall back to a
deterministic templated answer so the app always works offline.

Confidence is a transparent heuristic from retrieval similarity (and a small
bonus when SQL evidence is present).
"""
from typing import Optional

from app.config import settings
from app.schemas import Citation, SqlEvidence


def _confidence(citations: list[Citation], has_sql: bool) -> float:
    if not citations and not has_sql:
        return 0.0
    top = [c.score for c in citations[:3]]
    base = sum(top) / len(top) if top else 0.5
    if has_sql:
        base = min(1.0, base + 0.1)
    return round(base, 3)


def _context_block(citations: list[Citation]) -> str:
    lines = []
    for c in citations:
        tag = f"[{c.filename} p.{c.page} para.{c.para_idx}]"
        lines.append(f"{tag} (sim={c.score})\n{c.text}")
    return "\n\n".join(lines)


def _templated_answer(
    question: str, citations: list[Citation], sql: Optional[SqlEvidence]
) -> str:
    parts: list[str] = []
    if sql and sql.result:
        r = sql.result
        parts.append(
            f"Metric ({sql.intent}): count={r.get('count')}, "
            f"avg_time_to_ack_mins={r.get('avg_time_to_ack_mins')}, "
            f"median_time_to_ack_mins={r.get('median_time_to_ack_mins')}."
        )
    if citations:
        top = citations[0]
        parts.append(
            f"Per policy [{top.filename} p.{top.page} para.{top.para_idx}]: "
            f"{top.text[:400]}"
        )
    if not parts:
        return "I couldn't find supporting evidence to answer this."
    return "\n\n".join(parts)


def _claude_answer(
    question: str, citations: list[Citation], sql: Optional[SqlEvidence]
) -> str:
    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    sql_block = ""
    if sql:
        sql_block = (
            f"\nSQL_EVIDENCE (intent={sql.intent}):\n"
            f"query:\n{sql.sql}\nresult: {sql.result}\n"
        )
    system = (
        "You are an operations copilot. Answer ONLY from the provided evidence. "
        "Every factual claim must include an inline citation in the form "
        "[filename p.PAGE para.PARA] drawn from the retrieved chunks, and quote "
        "SQL numbers exactly as given. If the evidence is insufficient, say so. "
        "Do not reveal PII or help bypass security controls."
    )
    user = (
        f"QUESTION:\n{question}\n\n"
        f"RETRIEVED_CHUNKS:\n{_context_block(citations)}\n"
        f"{sql_block}\n"
        "Write a concise answer with citations, then one line: "
        "'Calculation:' explaining how the metric was derived if SQL was used."
    )
    msg = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=700,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    return "".join(b.text for b in msg.content if b.type == "text").strip()


def synthesize(
    question: str, citations: list[Citation], sql: Optional[SqlEvidence]
) -> tuple[str, float]:
    has_sql = sql is not None and bool(sql.result)
    if settings.anthropic_api_key:
        try:
            answer = _claude_answer(question, citations, sql)
        except Exception as e:  # graceful fallback on any API error
            answer = _templated_answer(question, citations, sql)
            answer += f"\n\n(Note: LLM synthesis unavailable: {e})"
    else:
        answer = _templated_answer(question, citations, sql)
    return answer, _confidence(citations, has_sql)
