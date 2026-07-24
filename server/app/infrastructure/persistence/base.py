"""Declarative base + metadata conventions (EDD §2, naming standards).

All ORM models inherit from :class:`Base`. A deterministic **constraint naming
convention** is attached to the metadata so Alembic emits stable, predictable names
for indexes/constraints (critical for reproducible migrations — EDD §17 / migration
foundation). Do not rename these patterns once migrations exist.

This module contains NO business logic and NO entity definitions — only the base.
"""

from __future__ import annotations

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# Stable naming convention for auto-generated constraints (Alembic best practice).
NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# Single logical schema for the operational store. Audit/analytics isolation (EDD §2)
# is applied at the tablespace/partition/RLS level in later steps, not via separate
# ORM schemas, to keep the model layer clean.
metadata_obj = MetaData(naming_convention=NAMING_CONVENTION)


class Base(DeclarativeBase):
    """Root declarative base for all persistence models."""

    metadata = metadata_obj

    def __repr__(self) -> str:  # pragma: no cover - convenience only
        pk = getattr(self, "id", None)
        return f"<{type(self).__name__} id={pk}>"
