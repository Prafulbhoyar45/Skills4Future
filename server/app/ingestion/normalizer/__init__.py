"""Normalizer (Phase 3.1): content blocks → clean Markdown.

Produces deterministic Markdown with normalized Unicode (NFC), whitespace, headings, lists,
tables, links, images, code blocks — and collapses duplicate blank lines. No AI.
"""

from __future__ import annotations

import re
import unicodedata

from app.ingestion.models import BlockType, ContentBlock

_MULTI_BLANK = re.compile(r"\n{3,}")


def _table_md(rows: list[list[str]]) -> str:
    if not rows:
        return ""
    width = max(len(r) for r in rows)
    norm = [r + [""] * (width - len(r)) for r in rows]
    header, body = norm[0], norm[1:]
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join(["---"] * width) + " |"]
    for r in body:
        lines.append("| " + " | ".join(r) + " |")
    return "\n".join(lines)


def _block_md(block: ContentBlock) -> str:
    if block.type is BlockType.HEADING:
        level = min(max(block.level or 1, 1), 6)
        return f"{'#' * level} {block.text}"
    if block.type is BlockType.PARAGRAPH:
        return block.text
    if block.type is BlockType.QUOTE:
        return f"> {block.text}"
    if block.type is BlockType.CODE:
        return f"```\n{block.text}\n```"
    if block.type is BlockType.LIST:
        return "\n".join(f"- {item}" for item in block.items)
    if block.type is BlockType.TABLE:
        return _table_md(block.rows)
    return ""


def normalize_text(text: str) -> str:
    """Unicode NFC + whitespace normalization + collapse blank lines."""
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = "\n".join(line.rstrip() for line in text.split("\n"))
    text = _MULTI_BLANK.sub("\n\n", text)
    return text.strip() + "\n"


def _title_redundant(title: str, blocks: list[ContentBlock]) -> bool:
    t = title.strip().lower()
    for b in blocks:
        if b.type is BlockType.HEADING:
            h = b.text.strip().lower()
            return h == t or h in t or t in h   # redundant either direction
        break
    return False


def to_markdown(blocks: list[ContentBlock], *, title: str | None = None) -> str:
    """Render blocks to normalized Markdown."""
    parts: list[str] = []
    if title and not _title_redundant(title, blocks):
        parts.append(f"# {title}")
    for block in blocks:
        md = _block_md(block).strip()
        if md:
            parts.append(md)
    return normalize_text("\n\n".join(parts))


__all__ = ["to_markdown", "normalize_text"]
