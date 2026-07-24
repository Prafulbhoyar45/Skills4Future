"""Shared column type helpers (EDD §3, §5).

Keeps enum/JSON column construction DRY and consistent across all models.
"""

from __future__ import annotations

from enum import Enum
from functools import lru_cache
from typing import TypeVar

from sqlalchemy import Enum as SAEnum

_E = TypeVar("_E", bound=Enum)


@lru_cache(maxsize=None)
def _cached_enum(enum_cls: type[Enum], name: str) -> SAEnum:
    return SAEnum(
        enum_cls,
        name=name,
        native_enum=True,
        create_type=True,
        values_callable=lambda e: [member.value for member in e],
    )


def pg_enum(enum_cls: type[_E], name: str) -> SAEnum:
    """Return a named native PostgreSQL enum type, **cached by name**.

    Caching returns the SAME type instance when a named enum (e.g. ``role_type``) is
    used by more than one column/table, so PostgreSQL emits a single ``CREATE TYPE``
    (avoids "type already exists"). ``values_callable`` persists the enum *value*
    strings (stable); ``name`` lets Alembic manage the type explicitly.
    """
    return _cached_enum(enum_cls, name)
