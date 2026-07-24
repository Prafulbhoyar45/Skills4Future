"""Tenant entity (EDD E33, §16 multi-tenant reservation).

Reserved boundary key. Nullable ``tenant_id`` on shardable entities references this
table via :class:`TenantScopedMixin`. Present now so multi-tenant is a config change,
not a re-architecture. Single-tenant deployments simply never populate it.
"""

from __future__ import annotations

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.persistence.base import Base
from app.infrastructure.persistence.mixins import (
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)


class Tenant(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "tenants"

    name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    slug: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
