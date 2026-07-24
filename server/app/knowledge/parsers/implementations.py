"""Concrete parsers (EDD §6). Text/HTML real (stdlib only); PDF/DOCX placeholders.

No external parsing libraries are added in Phase 2.4 (they belong with the ingestion
worker in a later phase). Text/Markdown/HTML are handled with the standard library so the
framework is exercisable end-to-end without dependencies. **No OCR, no AI.**
"""

from __future__ import annotations

from html.parser import HTMLParser as _StdHTMLParser

from app.infrastructure.persistence.enums import DocumentSourceFormat
from app.knowledge.parsers.base import ParsedDocument, Parser


def _decode(raw: bytes) -> str:
    for encoding in ("utf-8", "utf-16", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


class PlainTextParser(Parser):
    """Plain-text (and markdown-as-text) parser. Structure is derived by normalization."""

    format = DocumentSourceFormat.TEXT

    def parse(self, raw: bytes, *, content_type: str | None = None) -> ParsedDocument:
        return ParsedDocument(text=_decode(raw), metadata={"parser": "plain_text"})


class MarkdownParser(Parser):
    """Explicit markdown parser interface (opt-in). Maps to TEXT format.

    Provided as a distinct interface per the phase spec; treated as text (heading
    detection happens in normalization). Not the default TEXT parser (registry clash).
    """

    format = DocumentSourceFormat.TEXT

    def parse(self, raw: bytes, *, content_type: str | None = None) -> ParsedDocument:
        return ParsedDocument(text=_decode(raw), metadata={"parser": "markdown"})


class _TextExtractor(_StdHTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs) -> None:  # type: ignore[no-untyped-def]
        if tag in {"script", "style"}:
            self._skip += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"} and self._skip:
            self._skip -= 1

    def handle_data(self, data: str) -> None:
        if not self._skip and data.strip():
            self._parts.append(data)

    @property
    def text(self) -> str:
        return "\n".join(self._parts)


class HtmlParser(Parser):
    """HTML parser using the stdlib HTMLParser to strip tags and extract text."""

    format = DocumentSourceFormat.HTML

    def parse(self, raw: bytes, *, content_type: str | None = None) -> ParsedDocument:
        extractor = _TextExtractor()
        extractor.feed(_decode(raw))
        return ParsedDocument(text=extractor.text, metadata={"parser": "html"})


class PdfParser(Parser):
    """PDF parser INTERFACE placeholder (EDD §6). Real impl (with a PDF lib) lands with
    the ingestion worker in a later phase. No OCR."""

    format = DocumentSourceFormat.PDF

    def parse(self, raw: bytes, *, content_type: str | None = None) -> ParsedDocument:
        raise NotImplementedError(
            "PDF parsing is implemented with the ingestion worker (later phase)"
        )


class DocxParser(Parser):
    """DOCX parser INTERFACE placeholder (EDD §6). Real impl lands with the ingestion
    worker in a later phase."""

    format = DocumentSourceFormat.DOCX

    def parse(self, raw: bytes, *, content_type: str | None = None) -> ParsedDocument:
        raise NotImplementedError(
            "DOCX parsing is implemented with the ingestion worker (later phase)"
        )
