"""Parser registry + normalization tests (Phase 2.4, DB-free)."""

from __future__ import annotations

import pytest

from app.infrastructure.persistence.enums import DocumentSourceFormat
from app.knowledge.parsers import (
    NormalizationPipeline,
    ParsedDocument,
    UnsupportedFormatError,
    build_default_registry,
)
from app.knowledge.parsers.base import BlockType


@pytest.mark.unit
def test_registry_resolves_text_and_html() -> None:
    reg = build_default_registry()
    assert reg.supports(DocumentSourceFormat.TEXT)
    assert reg.supports(DocumentSourceFormat.HTML)
    assert reg.supports(DocumentSourceFormat.PDF)  # placeholder registered


@pytest.mark.unit
def test_plain_text_parser() -> None:
    reg = build_default_registry()
    parsed = reg.get(DocumentSourceFormat.TEXT).parse(b"hello world")
    assert parsed.text == "hello world"


@pytest.mark.unit
def test_html_parser_strips_tags() -> None:
    reg = build_default_registry()
    parsed = reg.get(DocumentSourceFormat.HTML).parse(b"<p>Hi</p><script>x=1</script>")
    assert "Hi" in parsed.text
    assert "x=1" not in parsed.text  # script content skipped


@pytest.mark.unit
def test_pdf_and_docx_are_placeholders() -> None:
    reg = build_default_registry()
    with pytest.raises(NotImplementedError):
        reg.get(DocumentSourceFormat.PDF).parse(b"%PDF")
    with pytest.raises(NotImplementedError):
        reg.get(DocumentSourceFormat.DOCX).parse(b"PK")


@pytest.mark.unit
def test_unsupported_format_raises() -> None:
    reg = build_default_registry()
    reg._parsers.pop(DocumentSourceFormat.FAQ, None)  # ensure absent
    with pytest.raises(UnsupportedFormatError):
        reg.get(DocumentSourceFormat.FAQ)


@pytest.mark.unit
def test_normalization_detects_structure() -> None:
    text = "# Title\n\nA paragraph here.\n\n```\ncode line\n```\n"
    result = NormalizationPipeline().run(ParsedDocument(text=text))
    types = {b.type for b in result.blocks}
    assert BlockType.HEADING in types
    assert BlockType.PARAGRAPH in types
    assert BlockType.CODE in types
    heading = next(b for b in result.blocks if b.type is BlockType.HEADING)
    assert heading.text == "Title"
