"""Document Intelligence contracts — a SEPARATE retrieval source from the Knowledge Base.

These types deliberately mirror, but do not reuse, the KB ``Citation``/``AnswerResult`` contracts:
KB citations bind to a governed ``kb_version_id``; document citations bind to an ephemeral,
session-scoped uploaded file (name/page/section/chunk). Keeping them distinct is what guarantees
"never merge embeddings, never mix indexes".
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum

from app.ai.contracts import AnswerSource


class DocumentFormat(str, Enum):
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    MARKDOWN = "md"
    PPTX = "pptx"


@dataclass(frozen=True)
class DocPage:
    """One logical page/slide/section of a parsed document."""

    page_no: int | None          # PDF page, PPTX slide; None where the format has no pages (DOCX/TXT)
    section: str | None          # nearest heading/slide title, if detected
    text: str


@dataclass(frozen=True)
class ParsedDocument:
    doc_id: uuid.UUID
    name: str
    fmt: DocumentFormat
    pages: list[DocPage]
    char_count: int
    scanned_image_only: bool = False   # PDF with no extractable text → OCR boundary

    @property
    def page_count(self) -> int:
        return len(self.pages)


@dataclass(frozen=True)
class DocChunk:
    doc_id: uuid.UUID
    doc_name: str
    chunk_id: uuid.UUID
    ordinal: int
    page: int | None
    section: str | None
    text: str
    vector: list[float] = field(default_factory=list, repr=False)


@dataclass(frozen=True)
class DocumentCitation:
    """A verifiable citation into an uploaded document (NOT a KB citation)."""

    doc_name: str
    page: int | None
    section: str | None
    chunk_ref: str        # stable, human-readable, e.g. "doc:report.pdf#p3.c2"
    score: float


@dataclass(frozen=True)
class DocumentAnswer:
    """Result of a document / combined query. Parallels AnswerResult but for the document source."""

    answer: str
    source: AnswerSource                       # UPLOADED_DOCUMENT | COMBINED | GENERAL_AI
    grounded: bool
    confidence: float
    language: str
    abstained: bool
    abstention_reason: str | None = None
    citations: list[DocumentCitation] = field(default_factory=list)   # document citations
    kb_citations: list = field(default_factory=list)                  # KB citations (combined only)
    provider: str | None = None
    model: str | None = None


class DocumentError(Exception):
    """Base for document-intelligence errors."""


class UnsupportedDocumentError(DocumentError):
    """Format not supported, or a required parser library/OCR engine is unavailable."""


class DocumentTooLargeError(DocumentError):
    """Upload exceeds the configured maximum size."""
