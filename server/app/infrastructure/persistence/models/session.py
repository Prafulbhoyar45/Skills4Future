"""Session & credential-token entities (EDD E7–E9, §8).

Entities: Session, RefreshToken, ApiKey. Tokens are stored **hashed** (never raw).
Token issuance/rotation/validation logic is the Backend phase (AICD §6) — this is
storage structure only.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.persistence.base import Base
from app.infrastructure.persistence.enums import ApiKeyStatus
from app.infrastructure.persistence.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.infrastructure.persistence.types import pg_enum

if TYPE_CHECKING:
    from app.infrastructure.persistence.models.identity import User


class Session(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """An authenticated login session (EDD E7). Server-authoritative."""

    __tablename__ = "sessions"
    __table_args__ = (
        # Partial-index hot path: active, non-expired sessions per user.
        Index("ix_sessions_user_id_active", "user_id", postgresql_where="revoked_at IS NULL"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(400), nullable=True)

    user: Mapped[User] = relationship(back_populates="sessions", lazy="joined")
    refresh_tokens: Mapped[list[RefreshToken]] = relationship(
        back_populates="session", cascade="all, delete-orphan", lazy="noload"
    )


class RefreshToken(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Rotating refresh token (EDD E8). Stored as a hash; single-use, revocable."""

    __tablename__ = "refresh_tokens"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False
    )
    token_hash: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="refresh_tokens", lazy="joined")
    session: Mapped[Session] = relationship(back_populates="refresh_tokens", lazy="joined")


class ApiKey(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Programmatic access credential (EDD E9). Hashed, scoped, revocable."""

    __tablename__ = "api_keys"
    __table_args__ = (
        Index("ix_api_keys_user_id_active", "user_id", postgresql_where="status = 'active'"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    key_hash: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    status: Mapped[ApiKeyStatus] = mapped_column(
        pg_enum(ApiKeyStatus, "api_key_status"), default=ApiKeyStatus.ACTIVE, nullable=False
    )
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="api_keys", lazy="joined")
