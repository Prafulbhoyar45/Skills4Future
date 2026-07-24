"""Event dispatcher & publisher interface (AICD §10).

An in-process, async dispatcher: handlers subscribe by event type; publishing invokes
all subscribed handlers. Handlers are idempotent by contract (AICD §10). The
``EventPublisher`` Protocol is the seam for a durable transport (message queue) added in
a later phase — the in-process dispatcher is the default implementation now.

No concrete business events or handlers are registered in Phase 2.3.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Awaitable, Callable
from functools import lru_cache
from typing import Any, Protocol

from app.logging import LogChannel, get_logger

_log = get_logger(LogChannel.APPLICATION)

EventHandler = Callable[[Any], Awaitable[None]]


class EventPublisher(Protocol):
    """Port for publishing events (AICD §10). Durable transport impl lands later."""

    async def publish(self, event: Any) -> None: ...


class EventDispatcher:
    """In-process pub/sub dispatcher. At-least-once within the process."""

    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = defaultdict(list)

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        self._handlers[event_type].append(handler)

    async def publish(self, event: Any) -> None:
        event_type = getattr(getattr(event, "metadata", None), "event_type", type(event).__name__)
        handlers = self._handlers.get(event_type, [])
        for handler in handlers:
            try:
                await handler(event)
            except Exception:  # noqa: BLE001 - one handler failure must not abort others
                _log.error(
                    "event.handler_failed",
                    extra={"event": "event.handler_failed", "event_type": event_type},
                )


@lru_cache(maxsize=1)
def get_dispatcher() -> EventDispatcher:
    """Return the process-wide in-process dispatcher (singleton)."""
    return EventDispatcher()
