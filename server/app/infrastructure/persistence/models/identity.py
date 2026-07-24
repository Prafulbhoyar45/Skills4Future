"""Identity & RBAC entities (EDD E1–E6, §8 User & Security Model).

Entities: User, Role, Permission, RolePermission (assoc), UserRole (assoc),
AuthCredential.

RBAC is **data-driven** (Role→Permission), so policy changes need no schema change
(EDD §8). Content authorization (role-scoped retrieval) is enforced later at query
time via chunk metadata + RLS — NOT via joins here (EDD §9/§14). No auth logic in
this phase — only structure and relationships.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.persistence.base import Base
from app.infrastructure.persistence.enums import RoleType
from app.infrastructure.persistence.mixins import (
    SoftDeleteMixin,
    TenantScopedMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)
from app.infrastructure.persistence.types import pg_enum

if TYPE_CHECKING:
    from app.infrastructure.persistence.models.session import (
        ApiKey,
        RefreshToken,
        Session,
    )


class User(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, TenantScopedMixin, Base):
    """A person (or service identity) interacting with the system (EDD E1)."""

    __tablename__ = "users"
    __table_args__ = (
        # Email unique per tenant (nullable tenant → global uniqueness in single-tenant).
        UniqueConstraint("tenant_id", "email", name="uq_users_tenant_id_email"),
    )

    email: Mapped[str] = mapped_column(String(320), nullable=False, index=True)
    # IdP subject for SSO/OIDC linkage (AICD §6). Nullable until IdP chosen (OI-6).
    external_subject: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    display_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    roles: Mapped[list[UserRole]] = relationship(
        back_populates="user", cascade="all, delete-orphan", lazy="selectin"
    )
    credential: Mapped[AuthCredential | None] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan", lazy="selectin"
    )
    sessions: Mapped[list[Session]] = relationship(
        back_populates="user", cascade="all, delete-orphan", lazy="noload"
    )
    refresh_tokens: Mapped[list[RefreshToken]] = relationship(
        back_populates="user", cascade="all, delete-orphan", lazy="noload"
    )
    api_keys: Mapped[list[ApiKey]] = relationship(
        back_populates="user", cascade="all, delete-orphan", lazy="noload"
    )


class Role(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Named role (EDD E2). Fixed set of four + reserved support (seeded)."""

    __tablename__ = "roles"

    key: Mapped[RoleType] = mapped_column(
        pg_enum(RoleType, "role_type"), nullable=False, unique=True
    )
    description: Mapped[str | None] = mapped_column(String(400), nullable=True)

    permissions: Mapped[list[RolePermission]] = relationship(
        back_populates="role", cascade="all, delete-orphan", lazy="selectin"
    )


class Permission(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Discrete capability grantable to roles (EDD E3)."""

    __tablename__ = "permissions"

    code: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(String(400), nullable=True)

    roles: Mapped[list[RolePermission]] = relationship(
        back_populates="permission", cascade="all, delete-orphan", lazy="noload"
    )


class RolePermission(TimestampMixin, Base):
    """Role↔Permission association (EDD E4). Composite PK."""

    __tablename__ = "role_permissions"

    role_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True
    )
    permission_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("permissions.id", ondelete="CASCADE"),
        primary_key=True,
    )

    role: Mapped[Role] = relationship(back_populates="permissions", lazy="joined")
    permission: Mapped[Permission] = relationship(back_populates="roles", lazy="joined")


class UserRole(TimestampMixin, Base):
    """User↔Role assignment (EDD E5). Composite PK supports future multi-role."""

    __tablename__ = "user_roles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("roles.id", ondelete="RESTRICT"), primary_key=True
    )

    user: Mapped[User] = relationship(back_populates="roles", lazy="joined")
    role: Mapped[Role] = relationship(lazy="joined")


class AuthCredential(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Authentication metadata (EDD E6). Stores hashes / IdP linkage — NO plaintext.

    Actual authentication logic (hashing, verification, JWT) is the Backend phase
    (AICD §6). This is storage structure only.
    """

    __tablename__ = "auth_credentials"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    # Password hash (nullable when auth is fully delegated to an external IdP).
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user: Mapped[User] = relationship(back_populates="credential", lazy="joined")
