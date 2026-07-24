"""System configuration & feature flags (EDD E27, E29, §9 Configuration Storage).

SystemConfiguration is versioned (history kept; optimistic locking). FeatureFlag holds
the persisted flag state (defaults OFF — HLD §19). The typed runtime settings loader
lives in ``app/config`` (LLD §9); this persists tenant/DB-backed overrides. Storage only.
"""

from __future__ import annotations

import uuid

from sqlalchemy import Boolean, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.persistence.base import Base
from app.infrastructure.persistence.enums import ConfigValueType
from app.infrastructure.persistence.mixins import (
    AuditColumnsMixin,
    TenantScopedMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
    VersionMixin,
)
from app.infrastructure.persistence.types import pg_enum


class SystemConfiguration(
    UUIDPrimaryKeyMixin, TimestampMixin, VersionMixin, AuditColumnsMixin, Base
):
    """Versioned system configuration entry (EDD E29). History retained."""

    __tablename__ = "system_configuration"
    __table_args__ = (
        UniqueConstraint("key", "version", name="uq_system_configuration_key_version"),
    )

    key: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    version: Mapped[int] = mapped_column(default=1, nullable=False)
    value_type: Mapped[ConfigValueType] = mapped_column(
        pg_enum(ConfigValueType, "config_value_type"), nullable=False
    )
    value: Mapped[str | None] = mapped_column(Text, nullable=True)  # serialized per value_type
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    description: Mapped[str | None] = mapped_column(String(400), nullable=True)


class FeatureFlag(UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin, Base):
    """Persisted feature flag (EDD E27 / HLD §19). Optional capabilities default OFF."""

    __tablename__ = "feature_flags"
    __table_args__ = (
        UniqueConstraint("tenant_id", "flag", name="uq_feature_flags_tenant_id_flag"),
    )

    flag: Mapped[str] = mapped_column(String(120), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    description: Mapped[str | None] = mapped_column(String(400), nullable=True)
