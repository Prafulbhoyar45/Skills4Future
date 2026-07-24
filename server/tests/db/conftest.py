"""Database test fixtures (Phase 2.2 testing foundation).

Tests marked ``@pytest.mark.db`` require a live PostgreSQL (with pgvector). When no
database is reachable, they are **skipped** (not failed) so the unit suite stays green
without infrastructure. CI runs a Postgres service and executes them.

Strategy: create a fresh schema via ``Base.metadata.create_all`` against the configured
(or ``S4F_TEST_DB_*``) database, yield an async session, and drop at the end. No demo
data is inserted here.
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio

_DB_AVAILABLE_ENV = "S4F_RUN_DB_TESTS"


def _db_tests_enabled() -> bool:
    # Explicit opt-in so local unit runs never hang trying to reach a DB.
    return os.getenv(_DB_AVAILABLE_ENV, "false").lower() == "true"


@pytest_asyncio.fixture
async def db_session() -> AsyncIterator[object]:
    if not _db_tests_enabled():
        pytest.skip(f"DB tests disabled (set {_DB_AVAILABLE_ENV}=true with a live Postgres)")

    # Imports are local so the unit suite does not require SQLAlchemy to collect this file
    # when DB tests are disabled.
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from app.config import get_settings
    from app.infrastructure.persistence.models import Base

    dsn = get_settings().database.dsn(driver="psycopg")
    engine = create_async_engine(dsn, poolclass=None)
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
