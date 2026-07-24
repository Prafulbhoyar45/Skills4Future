"""Content normalization pipeline (EDD §6 cleaning).

Deterministic, non-AI cleaning that turns parsed text into normalized structural blocks
ready for the (later) chunking stage:

* Unicode NFC normalization.
* Whitespace normalization (collapse runs; strip trailing).
* Heading detection (markdown ``#`` and ALL-CAPS short lines).
* Paragraph segmentation (blank-line separated).
* Code-block preservation (fenced ```` ``` ```` blocks kept intact).
* Table placeholder (fenced/pipe tables passed through as TABLE blocks).

Does NOT generate chunks or embeddings.
"""

from __future__ import annotations

import re
import unicodedata

from app.knowledge.parsers.base import BlockType, ContentBlock, ParsedDocument

_HEADING_MD = re.compile(r"^(#{1,6})\s+(.*)$")
_MULTISPACE = re.compile(r"[ \t]{2,}")
_MULTINEWLINE = re.compile(r"\n{3,}")


def normalize_text(text: str) -> str:
    """Unicode + whitespace normalization."""
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _MULTISPACE.sub(" ", text)
    text = _MULTINEWLINE.sub("\n\n", text)
    return text.strip()


def _looks_like_heading(line: str) -> bool:
    stripped = line.strip()
    return bool(stripped) and len(stripped) <= 80 and stripped.isupper()


class NormalizationPipeline:
    """Turns a :class:`ParsedDocument` into normalized structural blocks."""

    def run(self, parsed: ParsedDocument) -> ParsedDocument:
        text = normalize_text(parsed.text)
        blocks: list[ContentBlock] = []

        in_code = False
        code_lines: list[str] = []

        for raw_paragraph in text.split("\n\n"):
            lines = raw_paragraph.split("\n")
            for line in lines:
                fence = line.strip().startswith("```")
                if fence:
                    if in_code:
                        blocks.append(ContentBlock(BlockType.CODE, "\n".join(code_lines)))
                        code_lines = []
                        in_code = False
                    else:
                        in_code = True
                    continue
                if in_code:
                    code_lines.append(line)  # preserve code verbatim
                    continue

                md = _HEADING_MD.match(line)
                if md:
                    blocks.append(
                        ContentBlock(BlockType.HEADING, md.group(2).strip(), level=len(md.group(1)))
                    )
                elif "|" in line and line.count("|") >= 2:
                    blocks.append(ContentBlock(BlockType.TABLE, line.strip()))  # table placeholder
                elif _looks_like_heading(line):
                    blocks.append(ContentBlock(BlockType.HEADING, line.strip(), level=1))
                elif line.strip():
                    blocks.append(ContentBlock(BlockType.PARAGRAPH, line.strip()))

        if in_code and code_lines:  # unterminated fence
            blocks.append(ContentBlock(BlockType.CODE, "\n".join(code_lines)))

        return ParsedDocument(
            text=text,
            blocks=blocks,
            language_hint=parsed.language_hint,
            metadata={**parsed.metadata, "normalized": True},
        )
