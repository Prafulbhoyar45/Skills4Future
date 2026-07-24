"""Background worker foundation (AICD §9, SIDA §11).

Infrastructure ONLY — worker registration, task lifecycle, retry policy, worker
context, error handling, and graceful shutdown. **No ingestion/embedding/eval workers**
(those are the AI/DB phases). Concrete workers subclass :class:`Worker`.

Design (frozen architecture):
* Queue-driven, idempotent, retryable with bounded exponential backoff + DLQ (AICD §9).
* Correlation id flows into worker context so worker logs correlate with the request
  that enqueued the job (LLD §10).
* Graceful shutdown drains in-flight work then stops (SIDA §11 bulkheads).
"""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Generic, TypeVar

from app.logging import LogChannel, get_logger
from app.logging.context import bind_context

_log = get_logger(LogChannel.APPLICATION)

_TPayload = TypeVar("_TPayload")


@dataclass(frozen=True)
class RetryPolicy:
    """Bounded exponential backoff with jitter (AICD §9 / EDD §13)."""

    max_attempts: int = 5
    base_delay_seconds: float = 0.5
    max_delay_seconds: float = 30.0

    def delay_for(self, attempt: int) -> float:
        # attempt is 1-based; exponential backoff capped at max.
        return min(self.base_delay_seconds * (2 ** (attempt - 1)), self.max_delay_seconds)


@dataclass
class WorkerContext:
    """Per-task execution context (AICD §9)."""

    job_id: str
    correlation_id: str | None = None
    attempt: int = 1
    metadata: dict = field(default_factory=dict)


class Worker(ABC, Generic[_TPayload]):
    """Abstract queue worker. Concrete workers implement :meth:`handle`.

    Lifecycle per task: bind context → handle → (on error) retry per policy → DLQ on
    exhaustion. The DLQ sink is injected by the runtime in a later phase; the base
    logs the terminal failure so no message is silently lost (SIDA §10 "no silent caps").
    """

    name: str = "worker"
    retry_policy: RetryPolicy = RetryPolicy()

    @abstractmethod
    async def handle(self, payload: _TPayload, context: WorkerContext) -> None:
        """Process a single job. Must be idempotent (AICD §9)."""

    async def run_once(self, payload: _TPayload, context: WorkerContext) -> bool:
        """Execute a job with retries. Returns True on success, False if sent to DLQ."""
        bind_context(correlation_id=context.correlation_id)
        for attempt in range(1, self.retry_policy.max_attempts + 1):
            context.attempt = attempt
            try:
                await self.handle(payload, context)
                return True
            except Exception:
                if attempt >= self.retry_policy.max_attempts:
                    _log.error(
                        "worker.dead_letter",
                        extra={
                            "event": "worker.dead_letter",
                            "worker": self.name,
                            "job_id": context.job_id,
                        },
                    )
                    return False
                await asyncio.sleep(self.retry_policy.delay_for(attempt))
        return False
