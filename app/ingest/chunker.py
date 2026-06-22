"""Turn paragraph records into retrieval chunks.

Strategy: one chunk per paragraph; if a paragraph is very long, split it into
overlapping windows. Page/para metadata is carried onto every chunk so a
retrieved chunk can always be cited back to doc/page/paragraph.
"""
from typing import Any

MAX_CHARS = 1000
OVERLAP = 150


def chunk_paragraphs(paragraphs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    for p in paragraphs:
        text = p["text"]
        if len(text) <= MAX_CHARS:
            chunks.append({**p, "text": text})
            continue
        start = 0
        while start < len(text):
            window = text[start : start + MAX_CHARS]
            chunks.append({"page": p["page"], "para_idx": p["para_idx"], "text": window})
            if start + MAX_CHARS >= len(text):
                break
            start += MAX_CHARS - OVERLAP
    return chunks
