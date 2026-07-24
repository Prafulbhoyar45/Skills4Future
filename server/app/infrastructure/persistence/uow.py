"""Unit of Work foundation (LLD §4, EDD §13 transactions).

A thin async Unit of Work over an ``AsyncSession`` that owns the transaction boundary
and hands out **generic** repositories bound to the same session. Business use-cases (a
later phase) open a UoW, call repositories, and commit/rollback exactly once — keeping
transaction control out of repositories (LLD §4).

No business repositories are created here — only a generic factory.
"""

from __future__ import annotations

from types import TracebackType
from typing import TypeVar

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.persistence.base import Base
from app.infrastructure.persistence.repositories.base import BaseRepository

_M = TypeVar("_M", bound=Base)


class UnitOfWork:
    """Async unit-of-work wrapping a single session/transaction."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @property
    def session(self) -> AsyncSession:
        return self._session

    def repository(self, model: type[_M]) -> BaseRepository[_M]:
        """Return a generic repository for ``model`` bound to this UoW's session."""
        return BaseRepository(self._session, model)

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()

    async def flush(self) -> None:
        await self._session.flush()

    async def __aenter__(self) -> "UnitOfWork":
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        # Commit on clean exit, rollback on error (transaction management — EDD §13).
        if exc_type is not None:
            await self._session.rollback()
        else:
            await self._session.commit()
