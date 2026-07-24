"""Parser registry (EDD §6). Strategy selection by source format.

Concrete parsers register themselves; the registration/parsing worker resolves the
parser for a document's format. Unsupported formats raise ``UnsupportedFormatError``.
"""

from __future__ import annotations

from app.infrastructure.persistence.enums import DocumentSourceFormat
from app.knowledge.parsers.base import Parser, UnsupportedFormatError


class ParserRegistry:
    def __init__(self) -> None:
        self._parsers: dict[DocumentSourceFormat, Parser] = {}

    def register(self, parser: Parser) -> None:
        self._parsers[parser.format] = parser

    def get(self, fmt: DocumentSourceFormat) -> Parser:
        parser = self._parsers.get(fmt)
        if parser is None:
            raise UnsupportedFormatError(f"No parser registered for format '{fmt.value}'")
        return parser

    def supports(self, fmt: DocumentSourceFormat) -> bool:
        return fmt in self._parsers

    @property
    def formats(self) -> list[DocumentSourceFormat]:
        return list(self._parsers)


def build_default_registry() -> ParserRegistry:
    """Build the registry with the Phase 2.4 parsers.

    One parser per :class:`DocumentSourceFormat`. Markdown maps to the ``TEXT`` format
    in the frozen enum, so :class:`PlainTextParser` handles ``TEXT`` (its normalization
    detects markdown-style headings). :class:`MarkdownParser` exists as an explicit
    interface for callers that opt in, but is not the default for ``TEXT`` to avoid a
    registry key clash. HTML is handled with stdlib; PDF/DOCX are interface placeholders.
    """
    from app.knowledge.parsers.implementations import (
        DocxParser,
        HtmlParser,
        PdfParser,
        PlainTextParser,
    )

    registry = ParserRegistry()
    registry.register(PlainTextParser())   # TEXT (incl. markdown-as-text)
    registry.register(HtmlParser())        # HTML (stdlib tag stripping)
    registry.register(PdfParser())         # PDF  (placeholder)
    registry.register(DocxParser())        # DOCX (placeholder)
    return registry
