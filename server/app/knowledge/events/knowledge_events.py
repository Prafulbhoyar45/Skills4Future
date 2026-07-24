"""Knowledge domain events (AICD §10).

Concrete knowledge events dispatched via the framework's in-process dispatcher
(Phase 2.3). Each carries the versioned ``EventMetadata`` envelope (correlation id +
type). ``KnowledgeVersionPublished`` is a PLACEHOLDER — publishing (making a KB version
active/retrievable) is finalized alongside the AI phase; the event type is reserved here.

These are domain events (in-process). Their cross-boundary/integration forms and durable
transport are added in a later phase (AICD §10).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.events.base import EventMetadata

_NS = "knowledge"


def _meta(name: str) -> EventMetadata:
    return EventMetadata.for_type(f"{_NS}.{name}")


@dataclass
class DocumentRegistered:
    document_id: str
    owner_id: str | None
    source_format: str
    checksum: str
    language: str
    metadata: EventMetadata = field(default_factory=lambda: _meta("DocumentRegistered"))


@dataclass
class DocumentVersionCreated:
    document_id: str
    document_version_id: str
    kb_version_id: str
    state: str
    metadata: EventMetadata = field(default_factory=lambda: _meta("DocumentVersionCreated"))


@dataclass
class DocumentApproved:
    document_id: str
    document_version_id: str
    approved_by: str | None
    metadata: EventMetadata = field(default_factory=lambda: _meta("DocumentApproved"))


@dataclass
class DocumentArchived:
    document_id: str
    document_version_id: str
    metadata: EventMetadata = field(default_factory=lambda: _meta("DocumentArchived"))


@dataclass
class KnowledgeVersionCreated:
    kb_version_id: str
    version_number: int
    metadata: EventMetadata = field(default_factory=lambda: _meta("KnowledgeVersionCreated"))


@dataclass
class KnowledgeVersionPublished:
    """PLACEHOLDER event (reserved). Publishing is finalized with the AI phase."""

    kb_version_id: str
    version_number: int
    metadata: EventMetadata = field(default_factory=lambda: _meta("KnowledgeVersionPublished"))
