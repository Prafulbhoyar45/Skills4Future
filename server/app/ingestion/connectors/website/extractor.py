"""Main-content extraction (Phase 3.1).

Wraps the stdlib HTML parser to yield only meaningful content blocks, discarding boilerplate
(nav/header/footer/scripts/styles/menus/cookie banners/ads/sidebars/pagination) — the parser
already skips those subtrees; the extractor adds text-level boilerplate line filtering.
"""

from __future__ import annotations

import re

from app.ingestion.connectors.website.parser import BlockType, ParsedPage, parse

# Text-level boilerplate lines that survive tag stripping (cookie/consent/legal chrome).
_BOILERPLATE_LINE = re.compile(
    r"^(accept( all)? cookies|we use cookies|cookie policy|all rights reserved|"
    r"©.*|back to top|skip to (main )?content|subscribe to our newsletter|follow us)",
    re.I,
)


def extract(html: str) -> ParsedPage:
    """Parse + drop text-level boilerplate blocks."""
    parsed = parse(html)
    kept = []
    for block in parsed.blocks:
        if block.type in (BlockType.PARAGRAPH, BlockType.HEADING, BlockType.QUOTE) and (
            not block.text or _BOILERPLATE_LINE.match(block.text.strip())
        ):
            continue
        kept.append(block)
    parsed.blocks = kept
    return parsed
