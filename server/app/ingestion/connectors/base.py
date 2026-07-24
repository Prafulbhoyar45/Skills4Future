"""Abstract connector interface (Phase 3.1).

Every connector implements the 11-stage contract. Source-specific stages
(``discover``/``crawl``/``download``/``extract``) are abstract; the shared stages
(``clean``/``normalize``/``metadata``/``checksum``/``validate``/``save``) have concrete
defaults that delegate to the shared pipeline components — so every connector implements all
stages (by inheritance) and **no connector may bypass the pipeline** (the Pipeline drives them).

New connectors (PDF/DOCX/PPT/SharePoint/Confluence/…) subclass this and implement only the
four source-specific stages.
"""

from __future__ import annotations

import hashlib
from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass, field

from app.ingestion.cleaner import clean_markdown
from app.ingestion.config import IngestionConfig
from app.ingestion.metadata import infer as infer_metadata
from app.ingestion.models import (
    ApprovalState,
    ContentBlock,
    CrawlState,
    DocumentMetadata,
    IngestedDocument,
    PageType,
    RawPage,
)
from app.ingestion.normalizer import to_markdown
from app.ingestion.validator import ValidationResult
from app.ingestion.validator import validate as validate_doc


@dataclass
class ExtractResult:
    """Output of the connector's ``extract`` stage."""

    title: str
    language: str | None
    canonical_url: str
    last_modified: str | None
    blocks: list[ContentBlock] = field(default_factory=list)


class Connector(ABC):
    """Abstract source connector."""

    connector_id: str = "connector"
    connector_version: str = "3.1.0"

    def __init__(self, config: IngestionConfig) -> None:
        self.config = config

    # ---- source-specific stages (abstract) ----
    @abstractmethod
    def discover(self) -> CrawlState:
        """Seed the crawl (initial URLs / state)."""

    @abstractmethod
    def crawl(self, state: CrawlState) -> Iterator[RawPage]:
        """Yield downloaded raw items (drives download internally for stream sources)."""

    @abstractmethod
    def download(self, url: str) -> RawPage | None:
        """Fetch a single item (used by non-crawling connectors)."""

    @abstractmethod
    def extract(self, raw: RawPage) -> ExtractResult:
        """Extract meaningful content from a raw item (strip boilerplate)."""

    # ---- shared stages (concrete defaults; connectors may override) ----
    def normalize(self, extracted: ExtractResult) -> str:
        return to_markdown(extracted.blocks, title=extracted.title or None)

    def clean(self, markdown: str) -> str:
        return clean_markdown(markdown)

    def metadata(
        self, *, markdown: str, title: str, page_type: PageType, language: str | None
    ) -> DocumentMetadata:
        return infer_metadata(
            markdown=markdown, title=title, page_type=page_type, language=language
        )

    def checksum(self, text: str) -> str:
        return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()

    def validate(self, doc: IngestedDocument) -> ValidationResult:
        return validate_doc(doc, self.config.validation)

    def build_document(
        self, raw: RawPage, extracted: ExtractResult, markdown: str
    ) -> IngestedDocument:
        """Assemble the normalized document model from stage outputs (shared)."""
        title = extracted.title or raw.url
        meta = self.metadata(
            markdown=markdown, title=title, page_type=raw.page_type, language=extracted.language
        )
        return IngestedDocument(
            document_id=self._document_id(extracted.canonical_url),
            source=self.connector_id,
            url=raw.url,
            canonical_url=extracted.canonical_url,
            title=title,
            language=meta.language,
            page_type=raw.page_type,
            category=meta.category,
            section=None,
            subsection=None,
            markdown=markdown,
            raw_checksum=raw.raw_checksum,
            normalized_checksum=self.checksum(markdown),
            last_modified=extracted.last_modified or raw.last_modified,
            discovered_at=raw.fetched_at,
            knowledge_version=None,
            approval_state=ApprovalState.DRAFT,
            connector_version=self.connector_version,
            metadata=meta,
        )

    def save(self, doc: IngestedDocument, storage) -> str:  # type: ignore[no-untyped-def]
        return storage.save_document(doc)

    def _document_id(self, canonical_url: str) -> str:
        return hashlib.sha256(f"{self.connector_id}|{canonical_url}".encode()).hexdigest()[:24]
