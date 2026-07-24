"""Immutable audit log (EDD E22, §10 Audit Architecture).

Append-only, **hash-chained** (each record hashes the previous) so any alteration is
detectable (EDD §17). Stored as **self-contained snapshots** (JSONB) — not just FKs —
so provenance survives soft/hard deletes of referenced rows (EDD §10, §13).

Append-only enforcement (no UPDATE/DELETE) is applied at the DB-grant/RLS level in the
security step and at the repository level (AuditRepository is append+read only) — this
model defines structure. Range-partitioned by created_at (monthly) in prod (EDD §4).
"""

from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.persistence.base import Base
from app.infrastructure.persistence.enums import AuditEventType
from app.infrastructure.persistence.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.infrastructure.persistence.types import pg_enum


class AuditLog(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Immutable interaction / admin-action record (EDD E22 / FR-8)."""

    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_created_at", "created_at"),
        Index("ix_audit_logs_actor_id", "actor_id"),
        Index("ix_audit_logs_event_type", "event_type"),
        Index("ix_audit_logs_correlation_id", "correlation_id"),
    )

    event_type: Mapped[AuditEventType] = mapped_column(
        pg_enum(AuditEventType, "audit_event_type"), nullable=False
    )
    event: Mapped[str] = mapped_column(String(120), nullable=False)  # stable event slug
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    actor_role: Mapped[str | None] = mapped_column(String(40), nullable=True)
    correlation_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    trace_id: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Snapshot fields (self-contained; survive deletes of referenced rows).
    kb_version_ref: Mapped[str | None] = mapped_column(String(64), nullable=True)
    prompt_version_ref: Mapped[str | None] = mapped_column(String(64), nullable=True)
    payload: Mapped[dict | None] = mapped_column(JSONB, nullable=True)  # question/answer/source ids

    # Tamper-evidence chain (EDD §10/§17).
    prev_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    record_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)

    note: Mapped[str | None] = mapped_column(Text, nullable=True)
