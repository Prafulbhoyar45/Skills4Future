"""Structured JSON logging (LLD §10).

Implements the frozen logging architecture:

* **Structured JSON only** with a common envelope: ``timestamp``, ``level``,
  ``service``, ``channel``, ``correlation_id``, ``trace_id``, ``event`` + payload.
* **Nine channels** (LLD §10): application, ai, audit, security, performance,
  prompt, retrieval, evaluation, cost. Each answer/interaction is reconstructable
  from the retrieval + prompt + audit channels (EDD §10).
* **PII-aware redaction** applied centrally before emission (SIDA §6).
* **Correlation/trace ids** injected from context vars (see ``context.py``).

Phase 2.1 wires the machinery and the ``application`` channel. Other channels are
declared and usable now; the components that write heavily to them (AI, audit,
retrieval, …) arrive in later phases and simply call ``get_logger(<channel>)``.
"""

from __future__ import annotations

import logging
import sys
from enum import Enum
from typing import Any

from pythonjsonlogger import jsonlogger

from app.logging.context import correlation_id_var, trace_id_var

_SERVICE_NAME = "skills4future-server"

# Keys that must never appear in log output in cleartext (SIDA §6). Extended as
# real payloads are introduced; kept conservative and case-insensitive.
_REDACT_KEYS = frozenset(
    {
        "password",
        "secret",
        "token",
        "authorization",
        "api_key",
        "apikey",
        "refresh_token",
        "access_token",
        "email",
        "phone",
        "ssn",
    }
)
_REDACTED = "***REDACTED***"


class LogChannel(str, Enum):
    """The nine canonical log channels (LLD §10)."""

    APPLICATION = "application"
    AI = "ai"
    AUDIT = "audit"
    SECURITY = "security"
    PERFORMANCE = "performance"
    PROMPT = "prompt"
    RETRIEVAL = "retrieval"
    EVALUATION = "evaluation"
    COST = "cost"


class _ContextJsonFormatter(jsonlogger.JsonFormatter):
    """JSON formatter that injects the common envelope + context ids + redaction."""

    def add_fields(
        self,
        log_record: dict[str, Any],
        record: logging.LogRecord,
        message_dict: dict[str, Any],
    ) -> None:
        super().add_fields(log_record, record, message_dict)
        log_record.setdefault("timestamp", self.formatTime(record, self.datefmt))
        log_record["level"] = record.levelname
        log_record["service"] = _SERVICE_NAME
        log_record["channel"] = getattr(record, "channel", LogChannel.APPLICATION.value)
        log_record["correlation_id"] = correlation_id_var.get() or "-"
        log_record["trace_id"] = trace_id_var.get() or "-"
        # Central PII redaction (SIDA §6).
        for key in list(log_record.keys()):
            if key.lower() in _REDACT_KEYS and log_record[key] not in (None, "-"):
                log_record[key] = _REDACTED


class _ChannelAdapter(logging.LoggerAdapter):  # type: ignore[type-arg]
    """Binds a channel to every record emitted through this logger."""

    def process(
        self, msg: str, kwargs: dict[str, Any]
    ) -> tuple[str, dict[str, Any]]:
        extra = kwargs.setdefault("extra", {})
        extra.setdefault("channel", self.extra["channel"])
        return msg, kwargs


def configure_logging(level: str = "INFO", *, json_output: bool = True) -> None:
    """Install the root handler. Call ONCE at the composition root (LLD §9.1).

    ``json_output=False`` is only for readable local debugging; production always
    uses JSON (LLD §10).
    """
    root = logging.getLogger()
    root.setLevel(level.upper())
    for handler in list(root.handlers):  # idempotent re-config
        root.removeHandler(handler)

    handler = logging.StreamHandler(stream=sys.stdout)
    if json_output:
        handler.setFormatter(
            _ContextJsonFormatter("%(timestamp)s %(level)s %(name)s %(message)s")
        )
    else:  # pragma: no cover - dev convenience only
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s :: %(message)s")
        )
    root.addHandler(handler)


def get_logger(channel: LogChannel = LogChannel.APPLICATION) -> logging.LoggerAdapter:  # type: ignore[type-arg]
    """Return a channel-scoped structured logger (LLD §10).

    Usage::

        log = get_logger(LogChannel.APPLICATION)
        log.info("service.started", extra={"event": "startup"})
    """
    base = logging.getLogger(f"{_SERVICE_NAME}.{channel.value}")
    return _ChannelAdapter(base, {"channel": channel.value})
