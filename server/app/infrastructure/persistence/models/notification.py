"""Notification records (EDD E28, §7 optional).

Outbound notification storage (proactive announcements/deadlines — SRS §4.2 [O]).
Gated behind the ``notifications`` feature flag (default OFF). Storage only.
"""

from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.persistence.base import Base
from app.infrastructure.persistence.enums import NotificationStatus
from app.infrastructure.persistence.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.infrastructure.persistence.types import pg_enum


class Notification(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A user-facing notification (EDD E28)."""

    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_user_id_status", "user_id", "status"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[NotificationStatus] = mapped_column(
        pg_enum(NotificationStatus, "notification_status"),
        default=NotificationStatus.PENDING,
        nullable=False,
    )
