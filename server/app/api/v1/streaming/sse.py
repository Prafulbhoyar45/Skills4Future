"""Server-Sent Events formatting (AICD §5).

Event types: ``open``, ``token``, ``metadata``, ``citations``, ``confidence``, ``cost``,
``done``, ``error`` + heartbeats. Each event is serialized in the SSE wire format. Citations
and confidence are emitted as discrete events AFTER tokens (they are computed post-generation
in the AI layer — AICD §5).
"""

from __future__ import annotations

import json
from enum import Enum


class SSEEvent(str, Enum):
    OPEN = "open"
    TOKEN = "token"  # noqa: S105 - SSE event name, not a credential
    METADATA = "metadata"
    CITATIONS = "citations"
    CONFIDENCE = "confidence"
    COST = "cost"
    DONE = "done"
    ERROR = "error"


def format_event(event: SSEEvent, data: dict) -> str:
    """Serialize a named SSE event."""
    return f"event: {event.value}\ndata: {json.dumps(data, default=str)}\n\n"


def heartbeat() -> str:
    """SSE comment line to keep the connection alive during generation latency (AICD §5)."""
    return ": keep-alive\n\n"
