"""Engine & session management (EDD §11 pooling, §12, LLD §9/§12 DI).

Provides async engine + session factory built from validated settings. Engines are
created lazily and cached so importing this module never requires a live database
(important for tests, Alembic autogenerate, and CI without a DB).

Design decisions (traceable to frozen architecture):
* **psycopg3 single driver** for both sync (Alembic) and async (app) — ADR-0001 spirit.
* **Pool config from settings** (size, overflow, timeout, recycle, pre_ping) — EDD §11.
* **Server-side statement_timeout** applied per connection — EDD §11 performance guard.
* **Read-replica hook**: optional replica engine for read paths — EDD §11 read replicas.
* No business logic; no session-per-request wiring (that is the Backend phase, DI).
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from functools import lru_cache

from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings
from app.config.settings import DatabaseSettings


def _build_engine(db: DatabaseSettings, *, host: str | None = None) -> AsyncEngine:
    engine = create_async_engine(
        db.dsn(driver="psycopg", host=host),
        pool_size=db.pool_size,
        max_overflow=db.max_overflow,
        pool_timeout=db.pool_timeout_seconds,
        pool_recycle=db.pool_recycle_seconds,
        pool_pre_ping=db.pool_pre_ping,
        echo=db.echo_sql,
        future=True,
    )

    # Apply a server-side statement timeout on each new DBAPI connection (EDD §11).
    if db.statement_timeout_ms > 0:

        @event.listens_for(engine.sync_engine, "connect")
        def _set_statement_timeout(dbapi_conn, _record):  # type: ignore[no-untyped-def]
            # NB: use explicit cursor lifecycle, not `with ... as cur:` — under the async
            # psycopg driver the DBAPI cursor is a SQLAlchemy AsyncAdapt cursor that does not
            # implement the sync context-manager protocol (works for the sync Alembic driver too).
            cur = dbapi_conn.cursor()
            try:
                cur.execute(f"SET statement_timeout = {db.statement_timeout_ms}")
            finally:
                cur.close()

    return engine


@lru_cache(maxsize=1)
def get_engine() -> AsyncEngine:
    """Primary (read/write) async engine — memoized."""
    return _build_engine(get_settings().database)


@lru_cache(maxsize=1)
def get_read_engine() -> AsyncEngine:
    """Read-replica engine hook (EDD §11).

    Falls back to the primary when no replica host is configured, so read-path code
    can always target this engine without conditionals.
    """
    db = get_settings().database
    if not db.read_replica_host:
        return get_engine()
    return _build_engine(db, host=db.read_replica_host)


@lru_cache(maxsize=1)
def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    """Async session factory (unit-of-work). expire_on_commit=False for ergonomics."""
    return async_sessionmaker(
        bind=get_engine(),
        expire_on_commit=False,
        autoflush=False,
    )


async def get_session() -> AsyncIterator[AsyncSession]:
    """Yield a session with commit/rollback lifecycle (transaction management).

    Foundation helper; per-request wiring via DI is added in the Backend phase.
    """
    factory = get_sessionmaker()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


def reset_engines() -> None:
    """Clear cached engines/factories (used by tests to rebind to a test DB)."""
    get_engine.cache_clear()
    get_read_engine.cache_clear()
    get_sessionmaker.cache_clear()
