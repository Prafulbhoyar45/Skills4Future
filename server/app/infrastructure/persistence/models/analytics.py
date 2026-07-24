"""Analytics rollups & content gaps (EDD E30, E31, §9 Analytics Data Model).

Denormalized, read-optimized, PII-minimized rollups fed by ETL from replicas (EDD §9).
Range-partitioned by period. ContentGap clusters unanswered questions (FR-7.2).
Storage only — no aggregation logic (that is the Analytics worker, later phase).
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Index, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.persistence.base import Base
from app.infrastructure.persistence.mixins import (
    TenantScopedMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)


class AnalyticsRollup(UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin, Base):
    """Aggregated metric rollup for a dimension+period (EDD E30).

    Idempotent upsert key ``(metric, dimensions_hash, period_start)`` so late-arriving
    events reconcile without double counting (EDD §13 idempotency).
    """

    __tablename__ = "analytics_rollups"
    __table_args__ = (
        UniqueConstraint(
            "metric",
            "dimensions_hash",
            "period_start",
            name="uq_analytics_rollups_metric_dims_period",
        ),
        Index("ix_analytics_rollups_period_start", "period_start"),
    )

    metric: Mapped[str] = mapped_column(String(120), nullable=False)  # e.g. "deflection_rate"
    dimensions: Mapped[dict | None] = mapped_column(JSONB, nullable=True)  # e.g. {"language":"en"}
    dimensions_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    value: Mapped[dict | None] = mapped_column(JSONB, nullable=True)  # measures


class ContentGap(UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin, Base):
    """Clustered unanswered-question signal (EDD E31 / FR-7.2)."""

    __tablename__ = "content_gaps"
    __table_args__ = (
        Index("ix_content_gaps_frequency", "frequency"),
        Index("ix_content_gaps_language", "language"),
    )

    cluster_label: Mapped[str] = mapped_column(String(400), nullable=False)
    language: Mapped[str | None] = mapped_column(String(16), nullable=True)
    frequency: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    example_questions: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
