"""Knowledge metadata value objects (EDD §5/§6 metadata strategy).

Typed, validated **domain value objects** that carry and validate metadata through the
knowledge pipeline. They are distinct from the persistence models (Phase 2.2) — these
are the in-memory contracts used by services/workers; repositories translate them to/from
rows. Keeping them separate keeps the domain decoupled from the ORM (clean architecture).

These carry the retrieval-filter surface (role scope, language, effective/expiry) that the
AI Layer will later use (EDD §5) — but this phase only *stores* them; no retrieval.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.infrastructure.persistence.enums import (
    DocumentSourceFormat,
    KnowledgeLifecycleState,
    RoleType,
)


class SourceMetadata(BaseModel):
    """Provenance of a document (EDD §6 source tracking)."""

    source_format: DocumentSourceFormat
    source_authority: str | None = None      # for precedence resolution (FR-2.8 [TBC OI-5])
    origin_reference: str | None = None       # upstream system/URL/id


class ClassificationMetadata(BaseModel):
    """Audience/role scope + topic classification (EDD §5/§9)."""

    role_scopes: list[RoleType] = Field(default_factory=list)
    topic: str | None = None
    tags: list[str] = Field(default_factory=list)


class LanguageMetadata(BaseModel):
    """Language of the content (EDD §15). [Language set TBC — OI-1]."""

    language: str = "en"                      # ISO code
    translation_of: str | None = None         # document id of the base-language source


class CurriculumMetadata(BaseModel):
    """Skills4Future curriculum linkage (SRS domain). Optional, program-specific [TBC]."""

    program: str | None = None
    module: str | None = None
    cohort: str | None = None


class RetentionMetadata(BaseModel):
    """Effective/expiry window + retention policy key (EDD §6/§13). [Periods TBC OI-10]."""

    effective_date: datetime | None = None
    expiry_date: datetime | None = None
    retention_policy: str | None = None


class VersionMetadata(BaseModel):
    """KB version linkage (EDD §6)."""

    kb_version_number: int | None = None
    change_summary: str | None = None


class ApprovalMetadata(BaseModel):
    """Approval state snapshot (EDD §6). Decision detail is audited separately (EDD §10)."""

    state: KnowledgeLifecycleState = KnowledgeLifecycleState.DRAFT
    approved_by: str | None = None
    approved_at: datetime | None = None


class LifecycleMetadata(BaseModel):
    """Aggregate lifecycle view (composition of the above)."""

    approval: ApprovalMetadata = Field(default_factory=ApprovalMetadata)
    retention: RetentionMetadata = Field(default_factory=RetentionMetadata)


class DocumentMetadata(BaseModel):
    """Full metadata envelope for a document (EDD §6)."""

    title: str
    source: SourceMetadata
    classification: ClassificationMetadata = Field(default_factory=ClassificationMetadata)
    language: LanguageMetadata = Field(default_factory=LanguageMetadata)
    curriculum: CurriculumMetadata = Field(default_factory=CurriculumMetadata)
    retention: RetentionMetadata = Field(default_factory=RetentionMetadata)


class ChunkMetadataSpec(BaseModel):
    """Metadata attached to each prepared chunk (EDD §5 filter surface).

    This is the pre-filter surface for future retrieval (role/language/date). Phase 2.4
    prepares it structurally; no retrieval uses it yet.
    """

    role_scopes: list[RoleType] = Field(default_factory=list)
    language: str = "en"
    effective_date: datetime | None = None
    expiry_date: datetime | None = None
    topic: str | None = None
    tags: list[str] = Field(default_factory=list)
