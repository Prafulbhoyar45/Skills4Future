"""Event foundation (AICD §10).

Base classes for domain & integration events, an in-process dispatcher, and a publisher
interface. Phase 2.3 provides the FRAMEWORK only — **no concrete business events**
(ChatCompleted, DocumentApproved, …) which are defined in their owning phases.
"""

from app.events.base import DomainEvent, EventMetadata, IntegrationEvent
from app.events.dispatcher import EventDispatcher, EventHandler, EventPublisher, get_dispatcher

__all__ = [
    "EventMetadata",
    "DomainEvent",
    "IntegrationEvent",
    "EventDispatcher",
    "EventPublisher",
    "EventHandler",
    "get_dispatcher",
]
