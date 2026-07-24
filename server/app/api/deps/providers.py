"""Dependency providers (LLD §12 DI, EDD §13 transactions).

These are the only place request-scoped resources are constructed. Later phases add
business-service and (separately) auth/identity dependencies on top of these — they do
NOT exist yet (no auth/business in Phase 2.3).

Lifetimes (LLD §12):
* Settings — singleton (memoized).
* Session / UnitOfWork — **scoped** (per request).
* Repository factory — scoped (bound to the request session).
* Logger — cheap, per-request adapter.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Callable
from typing import Annotated, TypeVar

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.infrastructure.persistence.base import Base
from app.infrastructure.persistence.engine import get_sessionmaker
from app.infrastructure.persistence.repositories.base import BaseRepository
from app.infrastructure.persistence.uow import UnitOfWork
from app.logging import LogChannel, get_logger

_M = TypeVar("_M", bound=Base)


def get_settings_dep() -> Settings:
    """Provide the validated settings singleton (LLD §9.1)."""
    return get_settings()


async def get_db_session() -> AsyncIterator[AsyncSession]:
    """Provide a request-scoped async session with commit/rollback lifecycle.

    Mirrors ``engine.get_session`` but as a FastAPI dependency so it participates in
    request scope and is overridable in tests.
    """
    factory = get_sessionmaker()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def get_unit_of_work(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AsyncIterator[UnitOfWork]:
    """Provide a Unit of Work bound to the request session (LLD §4)."""
    yield UnitOfWork(session)


def get_repository_factory(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> Callable[[type[_M]], BaseRepository[_M]]:
    """Provide a factory that builds a GENERIC repository for any model (LLD §4).

    Business repositories subclass ``BaseRepository`` in a later phase; this generic
    factory is the seam they plug into.
    """

    def _factory(model: type[_M]) -> BaseRepository[_M]:
        return BaseRepository(session, model)

    return _factory


def get_request_logger() -> logging.LoggerAdapter:  # type: ignore[type-arg]
    """Provide the application-channel structured logger (LLD §10)."""
    return get_logger(LogChannel.APPLICATION)


# --- Typed dependency aliases (ergonomic, self-documenting) ---
SettingsDep = Annotated[Settings, Depends(get_settings_dep)]
SessionDep = Annotated[AsyncSession, Depends(get_db_session)]
UnitOfWorkDep = Annotated[UnitOfWork, Depends(get_unit_of_work)]
LoggerDep = Annotated["logging.LoggerAdapter", Depends(get_request_logger)]
