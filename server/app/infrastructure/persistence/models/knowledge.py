"""Knowledge base & vector store (EDD E13–E18, §5 Vector DB, §6 KB Design).

Entities: Document, KnowledgeBaseVersion, DocumentVersion, Chunk, Embedding,
ChunkMetadata.

Frozen-EDD design realized here:
* **Immutable, monotonic KB versions** (E14) — answers cite the version in effect.
* **Lifecycle** on DocumentVersion (draft→pending→approved→superseded→expired); only
  APPROVED content is retrievable (E15/§6).
* **Vector store** (E17): pgvector column + **HNSW** index with cosine ops (§5).
* **ChunkMetadata** (E18): the retrieval **pre-filter surface** — role scope, language,
  effective/expiry — indexed for *metadata-filter-before-ANN* (§5, security control).
* Embedding dimension is fixed at DDL time from settings (TBC — ARB OI-8); changing it
  after data exists requires blue/green reindex (§5).

No ingestion/retrieval logic — storage structure only.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config import get_settings
from app.infrastructure.persistence.base import Base
from app.infrastructure.persistence.enums import (
    DocumentSourceFormat,
    KnowledgeLifecycleState,
    RoleType,
)
from app.infrastructure.persistence.mixins import (
    AuditColumnsMixin,
    SoftDeleteMixin,
    TenantScopedMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
    VersionMixin,
)
from app.infrastructure.persistence.types import pg_enum

if TYPE_CHECKING:
    from app.infrastructure.persistence.models.interaction import Citation

# Fixed vector dimension at DDL time (EDD §5). Sourced from settings; [TBC — OI-8].
_EMBEDDING_DIM = get_settings().database.embedding_dimension


class KnowledgeBaseVersion(UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin, Base):
    """Immutable, monotonically-numbered KB version (EDD E14). Never hard-deleted."""

    __tablename__ = "kb_versions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "version_number", name="uq_kb_versions_tenant_id_version"),
        Index("ix_kb_versions_active", "is_active", postgresql_where="is_active = true"),
        # C-1 (ARB certification blocker): "exactly one active version" was enforced only by
        # procedure — the previous index was NOT unique, and two versions were successfully
        # activated during the audit. Two independent resolvers could then select DIFFERENT
        # versions, letting space validation pass against version A while retrieval read
        # version B — the cross-space serving ADR-015 exists to prevent.
        #
        # NULLS NOT DISTINCT (PostgreSQL 15+) is essential: tenant_id is nullable and every
        # current row is NULL. With default NULLS DISTINCT, unlimited NULL-tenant rows could
        # all be active and the constraint would enforce nothing.
        Index(
            "uq_kb_versions_single_active_per_tenant",
            "tenant_id",
            unique=True,
            postgresql_where="is_active = true",
            postgresql_nulls_not_distinct=True,
        ),
    )

    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # --- Embedding space provenance (ADR-015) -------------------------------------------
    # A KB version previously recorded nothing about how its vectors were produced, so
    # nothing prevented activating a version the runtime could not legally query. These
    # columns make the embedding space a first-class property of the version itself.
    # Nullable so they deploy ahead of any migration and backfill from existing rows;
    # `embedding_space_id` is the value runtime compatibility is actually decided on.
    embedding_provider: Mapped[str | None] = mapped_column(String(40), nullable=True)
    embedding_model: Mapped[str | None] = mapped_column(String(120), nullable=True)
    embedding_dimension: Mapped[int | None] = mapped_column(Integer, nullable=True)
    distance_metric: Mapped[str | None] = mapped_column(String(16), nullable=True)
    normalization: Mapped[str | None] = mapped_column(String(16), nullable=True)
    embedding_schema_version: Mapped[str | None] = mapped_column(String(16), nullable=True)
    embedding_space_id: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    embedding_created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class Document(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    SoftDeleteMixin,
    VersionMixin,
    AuditColumnsMixin,
    TenantScopedMixin,
    Base,
):
    """An approved KB source document (EDD E13). Raw bytes live in object storage."""

    __tablename__ = "documents"

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    source_format: Mapped[DocumentSourceFormat] = mapped_column(
        pg_enum(DocumentSourceFormat, "document_source_format"), nullable=False
    )
    # Origin/authority for precedence resolution (EDD §6 / FR-2.8 [TBC OI-5]).
    source_authority: Mapped[str | None] = mapped_column(String(200), nullable=True)
    # Reference to raw bytes in object storage (EDD §2) — never the bytes themselves.
    storage_ref: Mapped[str | None] = mapped_column(String(500), nullable=True)
    tags: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)
    # Self-referential relations (supersedes / translation-of) — EDD §6 document relationships.
    supersedes_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("documents.id", ondelete="SET NULL"), nullable=True
    )
    translation_of_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("documents.id", ondelete="SET NULL"), nullable=True
    )

    versions: Mapped[list[DocumentVersion]] = relationship(
        back_populates="document", cascade="all, delete-orphan", lazy="noload"
    )
    chunks: Mapped[list[Chunk]] = relationship(
        back_populates="document", cascade="all, delete-orphan", lazy="noload"
    )


class DocumentVersion(UUIDPrimaryKeyMixin, TimestampMixin, AuditColumnsMixin, Base):
    """A document's state within a KB version (EDD E15). Drives approval lifecycle."""

    __tablename__ = "document_versions"
    __table_args__ = (
        UniqueConstraint(
            "document_id", "kb_version_id", name="uq_document_versions_document_id_kb_version_id"
        ),
        Index("ix_document_versions_state", "state"),
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    kb_version_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("kb_versions.id", ondelete="RESTRICT"), nullable=False
    )
    state: Mapped[KnowledgeLifecycleState] = mapped_column(
        pg_enum(KnowledgeLifecycleState, "knowledge_lifecycle_state"),
        default=KnowledgeLifecycleState.DRAFT,
        nullable=False,
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    document: Mapped[Document] = relationship(back_populates="versions", lazy="joined")


class Chunk(UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin, Base):
    """A retrieval unit derived from a document (EDD E16)."""

    __tablename__ = "chunks"
    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "kb_version_id",
            "ordinal",
            name="uq_chunks_document_id_kb_version_id_ordinal",
        ),
        Index("ix_chunks_kb_version_id", "kb_version_id"),
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    kb_version_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("kb_versions.id", ondelete="CASCADE"), nullable=False
    )
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)  # position within document
    content: Mapped[str] = mapped_column(Text, nullable=False)

    embedding: Mapped[Embedding | None] = relationship(
        back_populates="chunk", uselist=False, cascade="all, delete-orphan", lazy="noload"
    )
    chunk_metadata: Mapped[ChunkMetadata | None] = relationship(
        back_populates="chunk", uselist=False, cascade="all, delete-orphan", lazy="joined"
    )
    document: Mapped[Document] = relationship(back_populates="chunks", lazy="noload")
    citations: Mapped[list[Citation]] = relationship(back_populates="chunk", lazy="noload")


class Embedding(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Vector representation of a chunk (EDD E17). pgvector + HNSW index (§5)."""

    __tablename__ = "embeddings"
    __table_args__ = (
        UniqueConstraint(
            "chunk_id",
            "embed_model_version",
            name="uq_embeddings_chunk_id_embed_model_version",
        ),
        # HNSW ANN index with cosine ops (EDD §5 — primary index; read-heavy chat).
        Index(
            "ix_embeddings_vector_hnsw",
            "vector",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"vector": "vector_cosine_ops"},
        ),
        # Embedding Space Contract v2 (bge-m3, 1024). pgvector fixes a width per column and
        # per index, so a second space needs its own storage and its own index. Same HNSW
        # parameters and the same cosine operator class, so retrieval behaviour is identical
        # — only the width differs.
        Index(
            "ix_embeddings_vector_1024_hnsw",
            "vector_1024",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"vector_1024": "vector_cosine_ops"},
        ),
    )

    chunk_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("chunks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Fixed dimension per embedding model (EDD §5). Mixed dims are not allowed in one index.
    # Contract v1 storage (1536). Nullable since ADR-016: a row belongs to exactly ONE
    # embedding space, so precisely one of the vector columns is populated.
    vector: Mapped[list[float] | None] = mapped_column(Vector(1536), nullable=True)
    # Contract v2 storage (1024, bge-m3 self-hosted).
    vector_1024: Mapped[list[float] | None] = mapped_column(Vector(1024), nullable=True)
    embed_model_version: Mapped[str] = mapped_column(String(120), nullable=False)

    chunk: Mapped[Chunk] = relationship(back_populates="embedding", lazy="joined")


class ChunkMetadata(TimestampMixin, Base):
    """Retrieval filter surface for a chunk (EDD E18, §5).

    Shares the chunk's id (1:1). The composite/GIN indexes here enforce
    **metadata-pre-filter-before-ANN** — a security control (role scoping) as well as a
    performance one (§5). ``role_scopes`` lists the roles authorized to retrieve the
    chunk (represents EDD's ``role_scope`` metadata; array supports overlapping role
    visibility per SRS §9 without changing the architecture).
    """

    __tablename__ = "chunk_metadata"
    __table_args__ = (
        # Composite pre-filter (language + effective window) — EDD §5.
        Index(
            "ix_chunk_metadata_language_effective_expiry",
            "language",
            "effective_date",
            "expiry_date",
        ),
        # GIN for role-scope array membership (:role = ANY(role_scopes)) and tags.
        Index("ix_chunk_metadata_role_scopes", "role_scopes", postgresql_using="gin"),
        Index("ix_chunk_metadata_tags", "tags", postgresql_using="gin"),
    )

    chunk_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("chunks.id", ondelete="CASCADE"), primary_key=True
    )
    role_scopes: Mapped[list[RoleType]] = mapped_column(
        ARRAY(pg_enum(RoleType, "role_type")), nullable=False, default=list
    )
    language: Mapped[str] = mapped_column(String(16), nullable=False)
    effective_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expiry_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    topic: Mapped[str | None] = mapped_column(String(200), nullable=True)
    tags: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)
    # Free-form provenance/source metadata (opaque).
    extra: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    chunk: Mapped[Chunk] = relationship(back_populates="chunk_metadata", lazy="joined")
