"""Language metadata (EDD E26, §15 Multi-Language Design).

The supported-language set is TBC (ARB OI-1). This table holds the registry; content
and messages carry a ``language`` code column. A FK from those columns to this table
may be added once the language set is ratified — deliberately omitted now to avoid
blocking inserts before OI-1 closes.
"""

from __future__ import annotations

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.persistence.base import Base
from app.infrastructure.persistence.mixins import TimestampMixin


class LanguageMetadata(TimestampMixin, Base):
    """A supported language (EDD E26). PK is the ISO code."""

    __tablename__ = "language_metadata"

    code: Mapped[str] = mapped_column(String(16), primary_key=True)  # e.g. "en", "pt-BR"
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # Whether this is a base/fallback language (EDD §15 fallback strategy).
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
