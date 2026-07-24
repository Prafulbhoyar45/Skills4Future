"""Cleaner (Phase 3.1): remove residual boilerplate from normalized Markdown.

Deterministic text hygiene AFTER normalization: drop repeated boilerplate lines, nav crumbs,
and empty headings. No AI.
"""

from __future__ import annotations

import re

_DROP = re.compile(r"^(home|menu|toggle navigation|search\.\.\.|›|»|\|)\s*$", re.I)


def clean_markdown(markdown: str) -> str:
    out: list[str] = []
    for line in markdown.split("\n"):
        stripped = line.strip()
        if _DROP.match(stripped):
            continue
        if re.match(r"^#{1,6}\s*$", stripped):  # empty heading
            continue
        out.append(line)
    cleaned = re.sub(r"\n{3,}", "\n\n", "\n".join(out))
    return cleaned.strip() + "\n"


__all__ = ["clean_markdown"]
