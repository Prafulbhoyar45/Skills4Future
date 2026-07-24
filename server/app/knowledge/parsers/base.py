"""Parser framework base (EDD §6 ingestion → cleaning).

Defines the parser contract and its output. Concrete parsers convert raw bytes into a
normalized textual representation for the (later) chunking stage. **No OCR, no AI.**
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum

from app.infrastructure.persistence.enums import DocumentSourceFormat


class BlockType(str, Enum):
    HEADING = "heading"
    PARAGRAPH = "paragraph"
    CODE = "code"
    TABLE = "table"


@dataclass(frozen=True)
class ContentBlock:
    """A structural unit of parsed content (used by chunking to respect boundaries)."""

    type: BlockType
    text: str
    level: int | None = None       # heading level


@dataclass
class ParsedDocument:
    """Result of parsing: plain text + structural blocks + detected language hint."""

    text: str
    blocks: list[ContentBlock] = field(default_factory=list)
    language_hint: str | None = None
    metadata: dict = field(default_factory=dict)


class Parser(ABC):
    """Abstract parser for a source format (EDD §6)."""

    format: DocumentSourceFormat

    @abstractmethod
    def parse(self, raw: bytes, *, content_type: str | None = None) -> ParsedDocument:
        """Parse raw bytes into a :class:`ParsedDocument`."""


class UnsupportedFormatError(Exception):
    """Raised when no parser is registered for a format (EDD §6 unsupported handling)."""
