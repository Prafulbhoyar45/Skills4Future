"""Reusable ORM mixins (EDD §4 table strategy, §13 data integrity).

These encode cross-cutting persistence patterns from the frozen EDD so every entity
applies them consistently (DRY — LLD §17):

* :class:`UUIDPrimaryKeyMixin`   — UUID PKs (EDD §17: distributed-safe, non-enumerable).
* :class:`TimestampMixin`        — created_at / updated_at (UTC, DB-side defaults).
* :class:`SoftDeleteMixin`       — deleted_at (EDD §13 soft delete; hard delete on DSR).
* :class:`VersionMixin`          — optimistic-locking version counter (EDD §13).
* :class:`AuditColumnsMixin`     — created_by / updated_by actor references (EDD §10).
* :class:`TenantScopedMixin`     — reserved nullable tenant_id (EDD §16 multi-tenant).

Timestamps use ``server_default=func.now()`` / ``onupdate`` so the DATABASE stamps
time — consistent with the platform rule that wall-clock is stamped at the boundary,
not in application code.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column


class UUIDPrimaryKeyMixin:
    """UUID v4 primary key generated in-DB (EDD §17)."""

    id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=func.gen_random_uuid(),  # pgcrypto/pg13+ built-in
    )


class TimestampMixin:
    """created_at / updated_at, DB-stamped in UTC."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class SoftDeleteMixin:
    """Soft delete via nullable ``deleted_at`` (EDD §13).

    Rows with a non-null ``deleted_at`` are logically deleted. Partial indexes on
    ``deleted_at IS NULL`` keep hot indexes small (EDD §11). Hard delete (DSR /
    retention) is a separate, governed operation performed in later phases.
    """

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None


class VersionMixin:
    """Optimistic-locking version counter (EDD §13).

    SQLAlchemy uses this as ``version_id_col`` on mutable aggregates to prevent lost
    updates under concurrent admin edits (e.g. Document, SystemConfiguration).
    """

    version_id: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class AuditColumnsMixin:
    """Actor attribution for admin-auditable rows (EDD §10).

    Nullable FKs to ``users.id`` — system/automated actions may leave them null.
    ``use_alter`` avoids circular-DDL ordering issues since many tables reference users.
    """

    # No explicit constraint name: the metadata naming convention (base.py) derives a
    # unique, per-table name (fk_<table>_created_by_users). use_alter defers the FK to a
    # post-create ALTER, avoiding circular-DDL ordering since many tables reference users.
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", use_alter=True),
        nullable=True,
    )
    updated_by: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", use_alter=True),
        nullable=True,
    )


class TenantScopedMixin:
    """Reserved multi-tenant boundary key (EDD §16, §33 Tenant entity).

    Nullable now (single-tenant), present on shardable entities so multi-tenant is a
    configuration change, not a re-architecture. RLS policies (EDD §14) will key on
    this column in a later step.
    """

    tenant_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("tenants.id", use_alter=True),
        nullable=True,
        index=True,
    )
