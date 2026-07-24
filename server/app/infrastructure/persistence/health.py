"""Database health-check foundation (EDD §12, HLD §14, AICD §4.9).

Provides a lightweight readiness probe used by the ``/health/ready`` endpoint in a
later phase. Confirms connectivity and that the pgvector extension is available.
No business logic; returns a structured result the API layer can serialize.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import text

from app.infrastructure.persistence.engine import get_engine


@dataclass(frozen=True)
class DatabaseHealth:
    """Structured health result."""

    connected: bool
    pgvector_available: bool
    detail: str | None = None


async def check_database_health() -> DatabaseHealth:
    """Ping the database and verify the pgvector extension is installed (EDD §5)."""
    try:
        engine = get_engine()
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
            result = await conn.execute(
                text("SELECT COUNT(*) FROM pg_extension WHERE extname = 'vector'")
            )
            has_vector = bool(result.scalar())
        return DatabaseHealth(connected=True, pgvector_available=has_vector)
    except Exception as exc:  # noqa: BLE001 - health probe must not raise
        return DatabaseHealth(connected=False, pgvector_available=False, detail=str(exc))
