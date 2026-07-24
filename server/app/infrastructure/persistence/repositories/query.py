"""Query primitives: pagination, sorting, specification (AICD §3/§8 foundation).

Generic building blocks used by the generic repositories. No entity- or business-
specific logic. These realize the AICD §3 list-query grammar (cursor pagination,
sort=field:dir, filter specifications) at the persistence layer.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Generic, TypeVar

from sqlalchemy import ColumnElement, and_, not_, or_
from sqlalchemy.orm import InstrumentedAttribute

_T = TypeVar("_T")


class SortDirection(str, Enum):
    ASC = "asc"
    DESC = "desc"


@dataclass(frozen=True)
class SortSpec:
    """A single sort clause: ``sort=field:asc|desc`` (AICD §3). ``field`` is whitelisted
    by the caller (repository), never taken raw from user input."""

    field: str
    direction: SortDirection = SortDirection.ASC


@dataclass(frozen=True)
class Pagination:
    """Cursor-based pagination (AICD §3 default), with optional offset fallback.

    ``cursor`` is an opaque marker (typically an encoded id/created_at) resolved by the
    repository. ``limit`` is bounded to avoid unbounded scans (performance — EDD §11).
    """

    limit: int = 50
    cursor: str | None = None
    offset: int | None = None  # admin fallback only

    def bounded_limit(self, *, maximum: int = 200) -> int:
        return max(1, min(self.limit, maximum))


@dataclass
class Page(Generic[_T]):
    """A page of results + metadata (AICD §11 response ``meta``)."""

    items: list[_T]
    next_cursor: str | None = None
    total: int | None = None
    extra: dict = field(default_factory=dict)


class Specification(ABC):
    """Specification pattern (AICD §8 foundation).

    A Specification encapsulates a reusable, composable filter as a SQLAlchemy boolean
    expression. Compose with ``&``, ``|``, ``~``. Business specifications are built on
    top of this in later phases — none are defined here.
    """

    @abstractmethod
    def to_expression(self) -> ColumnElement[bool]:
        """Return the SQLAlchemy boolean expression for this specification."""

    def __and__(self, other: "Specification") -> "Specification":
        return _AndSpecification(self, other)

    def __or__(self, other: "Specification") -> "Specification":
        return _OrSpecification(self, other)

    def __invert__(self) -> "Specification":
        return _NotSpecification(self)


class _AndSpecification(Specification):
    def __init__(self, *specs: Specification) -> None:
        self._specs = specs

    def to_expression(self) -> ColumnElement[bool]:
        return and_(*(s.to_expression() for s in self._specs))


class _OrSpecification(Specification):
    def __init__(self, *specs: Specification) -> None:
        self._specs = specs

    def to_expression(self) -> ColumnElement[bool]:
        return or_(*(s.to_expression() for s in self._specs))


class _NotSpecification(Specification):
    def __init__(self, spec: Specification) -> None:
        self._spec = spec

    def to_expression(self) -> ColumnElement[bool]:
        return not_(self._spec.to_expression())


class AttributeEquals(Specification):
    """Generic ``column == value`` specification (a reusable building block)."""

    def __init__(self, column: InstrumentedAttribute, value: object) -> None:
        self._column = column
        self._value = value

    def to_expression(self) -> ColumnElement[bool]:
        return self._column == self._value


class NotDeleted(Specification):
    """``deleted_at IS NULL`` specification for soft-deletable models (EDD §13)."""

    def __init__(self, deleted_at_column: InstrumentedAttribute) -> None:
        self._column = deleted_at_column

    def to_expression(self) -> ColumnElement[bool]:
        return self._column.is_(None)
