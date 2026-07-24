"""Worker registry & runner scaffolding (AICD §9, SIDA §11).

Registers workers by name and supports graceful shutdown. Concrete workers (ingestion,
embedding, evaluation, analytics, notification) are registered in their owning phases —
none are registered in Phase 2.3.
"""

from __future__ import annotations

import asyncio
from functools import lru_cache

from app.logging import LogChannel, get_logger
from workers.base import Worker

_log = get_logger(LogChannel.APPLICATION)


class WorkerRegistry:
    """Holds registered workers and coordinates graceful shutdown."""

    def __init__(self) -> None:
        self._workers: dict[str, Worker] = {}
        self._shutdown = asyncio.Event()

    def register(self, worker: Worker) -> None:
        if worker.name in self._workers:
            raise ValueError(f"Worker '{worker.name}' already registered")
        self._workers[worker.name] = worker
        _log.info("worker.registered", extra={"event": "worker.registered", "worker": worker.name})

    def get(self, name: str) -> Worker | None:
        return self._workers.get(name)

    @property
    def names(self) -> list[str]:
        return list(self._workers)

    def request_shutdown(self) -> None:
        """Signal graceful shutdown; runners drain in-flight work then stop (SIDA §11)."""
        self._shutdown.set()

    @property
    def is_shutting_down(self) -> bool:
        return self._shutdown.is_set()


@lru_cache(maxsize=1)
def get_worker_registry() -> WorkerRegistry:
    return WorkerRegistry()
