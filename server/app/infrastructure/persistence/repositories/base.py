"""Generic repository foundation (AICD §8, LLD §4 Repository pattern).

Provides GENERIC, entity-agnostic repositories only. **No business repositories**
(UserRepository, ChatRepository, …) are defined here — those are the Backend phase
(AICD §8) and will subclass these.

Layered so read/write concerns can be composed (Interface Segregation — LLD §17):
* ``ReadRepository``  — get / list / count / exists (may target the read replica).
* ``WriteRepository`` — add / delete / soft-delete (unit-of-work via the session).
* ``BaseRepository``  — both, the common default.

Transaction management is owned by the session/unit-of-work (``engine.get_session``);
repositories operate within an ambient transaction and do NOT commit implicitly.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC
from typing import Generic, TypeVar

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.persistence.base import Base
from app.infrastructure.persistence.mixins import SoftDeleteMixin
from app.infrastructure.persistence.repositories.query import (
    Page,
    Pagination,
    SortDirection,
    SortSpec,
    Specification,
)

_M = TypeVar("_M", bound=Base)


class ReadRepository(Generic[_M]):
    """Generic read-only repository over a model type."""

    model: type[_M]

    def __init__(self, session: AsyncSession, model: type[_M] | None = None) -> None:
        self._session = session
        if model is not None:
            self.model = model

    async def get(self, entity_id: uuid.UUID) -> _M | None:
        """Fetch by primary key (returns ``None`` if absent)."""
        return await self._session.get(self.model, entity_id)

    async def list(
        self,
        *,
        spec: Specification | None = None,
        sort: Sequence[SortSpec] | None = None,
        pagination: Pagination | None = None,
    ) -> Page[_M]:
        """List with optional specification filter, sorting, and offset pagination.

        Cursor pagination is layered by business repositories that know the cursor
        column; the generic base supports bounded offset pagination safely.
        """
        stmt = select(self.model)
        if spec is not None:
            stmt = stmt.where(spec.to_expression())
        if sort:
            for s in sort:
                col = getattr(self.model, s.field, None)
                if col is None:  # ignore unknown fields — never trust raw field names
                    continue
                stmt = stmt.order_by(col.desc() if s.direction is SortDirection.DESC else col.asc())

        page = pagination or Pagination()
        limit = page.bounded_limit()
        stmt = stmt.limit(limit)
        if page.offset:
            stmt = stmt.offset(page.offset)

        result = await self._session.execute(stmt)
        items = list(result.scalars().all())
        return Page(items=items)

    async def count(self, *, spec: Specification | None = None) -> int:
        stmt = select(func.count()).select_from(self.model)
        if spec is not None:
            stmt = stmt.where(spec.to_expression())
        result = await self._session.execute(stmt)
        return int(result.scalar_one())

    async def exists(self, *, spec: Specification) -> bool:
        stmt = select(select(self.model).where(spec.to_expression()).exists())
        result = await self._session.execute(stmt)
        return bool(result.scalar())


class WriteRepository(Generic[_M]):
    """Generic write repository. Operates within the ambient transaction."""

    model: type[_M]

    def __init__(self, session: AsyncSession, model: type[_M] | None = None) -> None:
        self._session = session
        if model is not None:
            self.model = model

    def add(self, entity: _M) -> _M:
        self._session.add(entity)
        return entity

    def add_all(self, entities: Sequence[_M]) -> Sequence[_M]:
        self._session.add_all(list(entities))
        return entities

    async def delete(self, entity: _M) -> None:
        """Hard delete (governed operation — DSR/retention). Prefer soft delete."""
        await self._session.delete(entity)

    async def soft_delete(self, entity: _M) -> None:
        """Soft delete if the model supports it (EDD §13); else raise."""
        if not isinstance(entity, SoftDeleteMixin):
            raise TypeError(f"{type(entity).__name__} does not support soft delete")
        from datetime import datetime

        entity.deleted_at = datetime.now(UTC)


class BaseRepository(ReadRepository[_M], WriteRepository[_M]):
    """Generic read+write repository. Business repositories subclass this later."""

    def __init__(self, session: AsyncSession, model: type[_M] | None = None) -> None:
        # Single shared session for both read and write mixins.
        ReadRepository.__init__(self, session, model)
        self._session = session
        if model is not None:
            self.model = model
