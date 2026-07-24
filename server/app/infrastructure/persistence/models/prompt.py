"""Prompt versioning (EDD E23, AIEO §4 PromptOps).

Immutable, semver-tagged prompt sets. Every answer records the prompt version used
(reproducibility/audit). Prompt assembly/execution logic is the AI phase — storage only.
"""

from __future__ import annotations

from sqlalchemy import Boolean, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.persistence.base import Base
from app.infrastructure.persistence.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class PromptVersion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """An immutable, versioned prompt template set (EDD E23)."""

    __tablename__ = "prompt_versions"
    __table_args__ = (
        UniqueConstraint("name", "version", name="uq_prompt_versions_name_version"),
    )

    name: Mapped[str] = mapped_column(String(120), nullable=False)  # e.g. "system.grounding"
    version: Mapped[str] = mapped_column(String(40), nullable=False)  # semver
    # Template body / structured parts (opaque here; assembled by PromptManager later).
    template: Mapped[str] = mapped_column(Text, nullable=False)
    variables: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
