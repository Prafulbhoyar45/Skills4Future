"""Persistence layer (EDD). Phase 2.2 — structure & generic access only.

Public surface for later phases (Backend/AI):
* ``Base`` / model metadata (schema).
* Engine & session factory (``get_engine``, ``get_session``, ``get_sessionmaker``).
* Health check (``check_database_health``).
* Generic repositories (``BaseRepository`` etc.) and query primitives.

NO business repositories, services, or DI wiring here — that is the Backend phase.
"""

from app.infrastructure.persistence.base import Base
from app.infrastructure.persistence.engine import (
    get_engine,
    get_read_engine,
    get_session,
    get_sessionmaker,
    reset_engines,
)
from app.infrastructure.persistence.health import DatabaseHealth, check_database_health

__all__ = [
    "Base",
    "DatabaseHealth",
    "check_database_health",
    "get_engine",
    "get_read_engine",
    "get_session",
    "get_sessionmaker",
    "reset_engines",
]
