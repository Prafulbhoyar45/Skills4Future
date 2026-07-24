"""Dependency-injection foundation (LLD §12, AICD §13).

FastAPI's dependency system is the composition root: request-scoped wiring of settings,
DB session, Unit of Work, generic repository factory, and logger. No business services
are provided here (there are none in Phase 2.3).
"""

from app.api.deps.providers import (
    LoggerDep,
    SessionDep,
    SettingsDep,
    UnitOfWorkDep,
    get_db_session,
    get_repository_factory,
    get_request_logger,
    get_settings_dep,
    get_unit_of_work,
)

__all__ = [
    "SettingsDep",
    "SessionDep",
    "UnitOfWorkDep",
    "LoggerDep",
    "get_settings_dep",
    "get_db_session",
    "get_unit_of_work",
    "get_repository_factory",
    "get_request_logger",
]
