"""Application lifespan (LLD §5, HLD §7).

Startup: configure structured logging, validate settings (fail-fast), record a startup
metric, and log readiness. Shutdown: dispose the database engine and log clean exit.

Deliberately does NOT open a DB connection at startup (readiness is probed via
``/health/ready``) so the app can start even if the DB is briefly unavailable and
reports DOWN via readiness — the orchestrator then gates traffic (SIDA §11). No business
or AI startup work here (later phases).
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings
from app.logging import LogChannel, configure_logging, get_logger
from app.observability import get_metrics

_log = get_logger(LogChannel.APPLICATION)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()  # fail-fast: raises on invalid config (LLD §9.1)
    configure_logging(level=settings.log_level.value, json_output=settings.log_json)
    get_metrics().increment("app_startup_total")
    _log.info(
        "app.startup",
        extra={
            "event": "app.startup",
            "app": settings.app_name,
            "version": settings.app_version,
            "environment": settings.environment.value,
            "api_version": settings.api_version,
        },
    )
    # AI runtime boot validation (operational safeguard). Fatal findings — unknown or
    # unsupported provider, missing credentials, mock embeddings in production, a runtime
    # embedding model incompatible with the stored vectors — abort startup, because none
    # of them self-heal and serving under them produces wrong answers rather than errors.
    # Quota exhaustion is deliberately NOT fatal: it is transient, and readiness carries
    # the truth so the service can recover in place instead of crash-looping.
    from app.core.boot_validation import enforce_boot_validation

    await enforce_boot_validation(verify_capability=settings.ai.verify_providers_on_boot)

    try:
        yield
    finally:
        # Graceful shutdown: dispose the DB engine pool (SIDA §11).
        try:
            from app.infrastructure.persistence.engine import get_engine

            await get_engine().dispose()
        except Exception as exc:
            # Previously swallowed silently: a failed pool disposal (leaked connections) was
            # invisible in production. Shutdown still proceeds — we only make the failure
            # observable. (Maintenance: observability improvement.)
            _log.warning(
                "app.shutdown.engine_dispose_failed",
                extra={
                    "event": "app.shutdown.engine_dispose_failed",
                    "error_type": type(exc).__name__,
                },
            )
        _log.info("app.shutdown", extra={"event": "app.shutdown"})
