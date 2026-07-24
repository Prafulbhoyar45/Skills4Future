"""SSE streaming (AICD §5). Consumes AIOrchestrator output; no AI logic."""

from app.api.v1.streaming.adapter import stream_chat
from app.api.v1.streaming.sse import SSEEvent, format_event, heartbeat

__all__ = ["SSEEvent", "format_event", "heartbeat", "stream_chat"]
