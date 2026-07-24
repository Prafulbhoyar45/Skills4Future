"""Structured logging foundation (LLD §10).

Public surface:

* ``LogChannel``  — the nine canonical log channels.
* ``configure_logging`` — install the JSON handler + redaction (call once at startup).
* ``get_logger`` — obtain a channel-scoped structured logger.
* ``correlation_id_var`` / ``trace_id_var`` — request-scoped context ids.
* ``bind_context`` / ``new_correlation_id`` — helpers to set the ids per request.
"""

from app.logging.context import (
    bind_context,
    correlation_id_var,
    new_correlation_id,
    trace_id_var,
)
from app.logging.logger import LogChannel, configure_logging, get_logger

__all__ = [
    "LogChannel",
    "bind_context",
    "configure_logging",
    "correlation_id_var",
    "get_logger",
    "new_correlation_id",
    "trace_id_var",
]
