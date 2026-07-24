"""Ingestion logging (Phase 3.1). Reuses the platform's structured logging (LLD §10).

Ingestion is not AI — it logs on the ``application`` channel with a job-scoped prefix, so
ingestion runs correlate in the same log pipeline as the rest of the platform. Falls back to
stdlib logging when run standalone (CLI without the full app).
"""

from __future__ import annotations

import logging


def get_ingestion_logger():  # type: ignore[no-untyped-def]
    """Return the application-channel structured logger, or a stdlib fallback."""
    try:
        from app.logging import LogChannel, get_logger

        return get_logger(LogChannel.APPLICATION)
    except Exception:  # pragma: no cover - standalone CLI without full app
        logger = logging.getLogger("skills4future.ingestion")
        if not logger.handlers:
            logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
        return logger


__all__ = ["get_ingestion_logger"]
