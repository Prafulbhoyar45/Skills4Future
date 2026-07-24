"""Provider usage accounting (EDD E25, §9 Analytics; AIEO §3 Cost Monitor).

Per-request provider/token/cost record. Range-partitioned by created_at in prod
(EDD §4). Feeds cost rollups and alerts. Storage only — no metering logic.
"""

from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.persistence.base import Base
from app.infrastructure.persistence.enums import ProviderCapability, ProviderType
from app.infrastructure.persistence.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.infrastructure.persistence.types import pg_enum


class ProviderUsage(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Per-request provider/token/cost accounting (EDD E25)."""

    __tablename__ = "provider_usage"
    __table_args__ = (
        Index("ix_provider_usage_created_at", "created_at"),
        Index("ix_provider_usage_provider", "provider"),
    )

    message_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("messages.id", ondelete="SET NULL"), nullable=True
    )
    provider: Mapped[ProviderType] = mapped_column(
        pg_enum(ProviderType, "provider_type"), nullable=False
    )
    capability: Mapped[ProviderCapability] = mapped_column(
        pg_enum(ProviderCapability, "provider_capability"), nullable=False
    )
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    tokens_in: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    tokens_out: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Monetary estimate — explicit currency + precision (never an ambiguous float).
    cost_estimate: Mapped[float | None] = mapped_column(Numeric(12, 6), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    is_fallback: Mapped[bool] = mapped_column(default=False, nullable=False)
