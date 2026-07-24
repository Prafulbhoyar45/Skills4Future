"""Ingestion domain models (Phase 3.1).

Value objects passed through the pipeline. The :class:`IngestedDocument` is the normalized
output — its fields map cleanly to the frozen Knowledge Platform (EDD §6) so a later phase can
register it via ``DocumentRegistrationService`` WITHOUT modifying any existing module.

No AI, no persistence coupling — pure data.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class BlockType(str, Enum):
    """A structural content unit (shared by parser/normalizer/connector — leaf type)."""

    HEADING = "heading"
    PARAGRAPH = "paragraph"
    LIST = "list"
    TABLE = "table"
    CODE = "code"
    QUOTE = "quote"


@dataclass
class ContentBlock:
    type: BlockType
    text: str = ""
    level: int = 0
    items: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)
    href: str | None = None


class PageType(str, Enum):
    """Classified page type (public knowledge only; authenticated pages are IGNORED)."""

    HOMEPAGE = "homepage"
    ABOUT = "about"
    FOUNDATION_COURSE = "foundation_course"
    ADVANCED_COURSE = "advanced_course"
    COURSE = "course"
    FAQ = "faq"
    CONTACT = "contact"
    POLICY = "policy"
    ELIGIBILITY = "eligibility"
    PROGRAM = "program"
    STATIC = "static"
    IGNORED = "ignored"           # login/dashboard/profile/certificates/PII → excluded


class Category(str, Enum):
    """Inferred content category (metadata)."""

    PROGRAM = "program"
    COURSE = "course"
    FOUNDATION = "foundation"
    ADVANCED = "advanced"
    FAQ = "faq"
    POLICY = "policy"
    ABOUT = "about"
    CONTACT = "contact"
    GENERAL = "general"


class ApprovalState(str, Enum):
    """Mirrors the frozen KB lifecycle (EDD §6). Ingested docs start as DRAFT — approval is a
    Knowledge Platform concern, not ingestion's."""

    DRAFT = "draft"


@dataclass
class DocumentMetadata:
    """Inferred metadata (Phase 3.1 metadata spec)."""

    category: Category = Category.GENERAL
    language: str = "en"
    keywords: list[str] = field(default_factory=list)
    reading_time_minutes: int = 0
    word_count: int = 0
    program: str | None = None
    course: str | None = None


@dataclass
class IngestedDocument:
    """The normalized ingestion output (Phase 3.1 document model).

    Field names chosen so a later importer can map directly to the Knowledge Platform
    (title/source_format/language/role_scope/kb_version) without changes.
    """

    document_id: str
    source: str                     # connector id, e.g. "website:skills4future.in"
    url: str
    canonical_url: str
    title: str
    language: str
    page_type: PageType
    category: Category
    section: str | None
    subsection: str | None
    markdown: str
    raw_checksum: str
    normalized_checksum: str
    last_modified: str | None
    discovered_at: str
    knowledge_version: str | None    # tagged by a later publish step; None at ingest
    approval_state: ApprovalState
    connector_version: str
    metadata: DocumentMetadata = field(default_factory=DocumentMetadata)

    def to_dict(self) -> dict:
        d = self.__dict__.copy()
        d["page_type"] = self.page_type.value
        d["category"] = self.category.value
        d["approval_state"] = self.approval_state.value
        d["metadata"] = {
            **self.metadata.__dict__,
            "category": self.metadata.category.value,
        }
        return d


@dataclass
class RawPage:
    """A downloaded page before extraction."""

    url: str
    canonical_url: str
    html: str
    page_type: PageType
    depth: int
    fetched_at: str
    last_modified: str | None = None
    status: int = 200

    @property
    def raw_checksum(self) -> str:
        import hashlib

        return hashlib.sha256(self.html.encode("utf-8", "replace")).hexdigest()


@dataclass
class CrawlState:
    """Persistable crawl state for incremental / resumable crawls."""

    root_url: str
    domain: str
    visited: set[str] = field(default_factory=set)
    queued: list[tuple[str, int]] = field(default_factory=list)   # (url, depth)
    discovered: set[str] = field(default_factory=set)
    seen_content_checksums: set[str] = field(default_factory=set)
    seen_urls: set[str] = field(default_factory=set)

    def to_dict(self) -> dict:
        return {
            "root_url": self.root_url,
            "domain": self.domain,
            "visited": sorted(self.visited),
            "queued": self.queued,
            "discovered": sorted(self.discovered),
            "seen_content_checksums": sorted(self.seen_content_checksums),
            "seen_urls": sorted(self.seen_urls),
        }

    @classmethod
    def from_dict(cls, d: dict) -> "CrawlState":
        return cls(
            root_url=d["root_url"],
            domain=d["domain"],
            visited=set(d.get("visited", [])),
            queued=[tuple(x) for x in d.get("queued", [])],
            discovered=set(d.get("discovered", [])),
            seen_content_checksums=set(d.get("seen_content_checksums", [])),
            seen_urls=set(d.get("seen_urls", [])),
        )
