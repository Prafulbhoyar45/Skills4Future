"""Knowledge test fixtures (Phase 2.4).

``@pytest.mark.db`` tests need a live PostgreSQL (skipped otherwise, like Phase 2.2).
Opt in with ``S4F_RUN_DB_TESTS=true`` and a reachable database.
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio


@pytest_asyncio.fixture
async def db_session() -> AsyncIterator[object]:
    if os.getenv("S4F_RUN_DB_TESTS", "false").lower() != "true":
        pytest.skip("DB tests disabled (set S4F_RUN_DB_TESTS=true with a live Postgres)")

    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from app.config import get_settings
    from app.infrastructure.persistence.models import Base

    engine = create_async_engine(get_settings().database.dsn(driver="psycopg"))
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with factory() as session:
            yield session
    finally:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        await engine.dispose()
