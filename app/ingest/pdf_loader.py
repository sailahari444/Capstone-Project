"""Extract text from a PDF while preserving the metadata needed for citations.

Returns a list of paragraph records:
    {"page": int, "para_idx": int, "text": str}
plus a raw_json structure (page -> list of block texts) for the documents table.
"""
from typing import Any

import fitz  # PyMuPDF


def load_pdf(path: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    doc = fitz.open(path)
    paragraphs: list[dict[str, Any]] = []
    raw_pages: dict[str, Any] = {}

    for page_number in range(len(doc)):
        page = doc[page_number]
        # "blocks" gives (x0, y0, x1, y1, text, block_no, block_type)
        blocks = page.get_text("blocks")
        # Keep text blocks only (block_type == 0), sorted top-to-bottom then left
        text_blocks = [b for b in blocks if b[6] == 0 and b[4].strip()]
        text_blocks.sort(key=lambda b: (round(b[1]), round(b[0])))

        raw_pages[str(page_number + 1)] = [b[4].strip() for b in text_blocks]

        for para_idx, b in enumerate(text_blocks):
            cleaned = " ".join(b[4].split())  # collapse whitespace/newlines
            if cleaned:
                paragraphs.append(
                    {"page": page_number + 1, "para_idx": para_idx, "text": cleaned}
                )

    doc.close()
    return paragraphs, {"pages": raw_pages}
