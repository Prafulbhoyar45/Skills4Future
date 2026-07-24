"""Generic repository foundation (AICD §8). No business repositories in Phase 2.2."""

from app.infrastructure.persistence.repositories.base import (
    BaseRepository,
    ReadRepository,
    WriteRepository,
)
from app.infrastructure.persistence.repositories.query import (
    AttributeEquals,
    NotDeleted,
    Page,
    Pagination,
    SortDirection,
    SortSpec,
    Specification,
)

__all__ = [
    "BaseRepository",
    "ReadRepository",
    "WriteRepository",
    "Specification",
    "AttributeEquals",
    "NotDeleted",
    "SortSpec",
    "SortDirection",
    "Pagination",
    "Page",
]
