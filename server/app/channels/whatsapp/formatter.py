"""Render a grounded answer for WhatsApp's plain-text surface: strip inline [source N] markers and
append a human-readable Sources list of DOCUMENT TITLES — never internal chunk/document IDs."""
from __future__ import annotations

import re

_SOURCE_MARKER = re.compile(r"\s*\[source\s+\d+\]", re.IGNORECASE)
_MAX = 3900  # WhatsApp text body limit is 4096; leave headroom for the sources block


def format_answer(answer_text: str, source_titles: list[str], *, abstained: bool) -> str:
    body = _SOURCE_MARKER.sub("", answer_text or "").strip()
    if abstained or not source_titles:
        return body[:_MAX]
    # de-duplicate while preserving order
    seen: list[str] = []
    for t in source_titles:
        if t and t not in seen:
            seen.append(t)
    if not seen:
        return body[:_MAX]
    sources = "\n".join(f"• {t}" for t in seen[:6])
    return (body[:_MAX] + "\n\n*Sources*\n" + sources).strip()


def unsupported_reply(kind: str) -> str:
    return (
        "Sorry — I can only understand text messages and PDF documents right now. "
        f"(received: {kind}). Please send your question as text, or attach a PDF."
    )
