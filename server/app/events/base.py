"""Event base classes (AICD §10, §11 event DTO standards).

Every event carries a versioned envelope: ``event_type``, ``schema_version``,
``occurred_at``, ``correlation_id`` (AICD §10). ``occurred_at`` is NOT stamped at
construction here — per the platform determinism rule, wall-clock is stamped at the
publish boundary (dispatcher), so events remain pure/reproducible.

* **DomainEvent** — something happened inside a bounded context (in-process).
* **IntegrationEvent** — crosses a boundary (queue/webhook) — same envelope + delivery
  semantics documented in AICD §10.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.logging.context import correlation_id_var


@dataclass(frozen=True)
class EventMetadata:
    """Versioned event envelope (AICD §10)."""

    event_type: str
    schema_version: int = 1
    correlation_id: str | None = None
    occurred_at: str | None = None  # stamped at publish time by the dispatcher

    @staticmethod
    def for_type(event_type: str, *, schema_version: int = 1) -> "EventMetadata":
        return EventMetadata(
            event_type=event_type,
            schema_version=schema_version,
            correlation_id=correlation_id_var.get(),
        )


@dataclass(frozen=True)
class DomainEvent:
    """Base in-process domain event. Concrete events subclass this (later phases)."""

    metadata: EventMetadata = field(default_factory=lambda: EventMetadata.for_type("domain.event"))


@dataclass(frozen=True)
class IntegrationEvent:
    """Base cross-boundary integration event (queue/webhook). At-least-once delivery."""

    metadata: EventMetadata = field(
        default_factory=lambda: EventMetadata.for_type("integration.event")
    )
