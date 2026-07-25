"""Runtime embedding-space guard (ADR-015, TASK 2).

Startup validation already refuses to boot into an incompatible space. This guard covers
the case startup cannot: a KB version activated **while the process is running**. Between
that activation and a restart, a live process would otherwise embed queries in one space
and search vectors in another — the failure mode with no symptom.

Cost is bounded by a short TTL cache: the active KB's space is re-read at most once per
``DEFAULT_TTL_SECONDS`` rather than once per query, so the steady-state overhead of the
guard is zero database work.

The guard **rejects**; it never degrades. There is no safe partial behaviour when the
geometry is wrong — the alternative to refusing is answering confidently from chunks
selected by a meaningless distance.
"""

from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass

from app.ai.embeddings.space import (
    EmbeddingSpace,
    IncompatibleEmbeddingSpaceError,
    runtime_embedding_space,
)
from app.logging import LogChannel, get_logger

_log = get_logger(LogChannel.APPLICATION)

DEFAULT_TTL_SECONDS = 30.0


@dataclass(frozen=True)
class _Cached:
    at: float
    space: EmbeddingSpace | None
    version_id: uuid.UUID | None
    version_number: int | None


class EmbeddingSpaceGuard:
    """Verifies runtime ↔ active-KB space compatibility, with a bounded-staleness cache."""

    def __init__(self, ttl_seconds: float = DEFAULT_TTL_SECONDS) -> None:
        self._ttl = ttl_seconds
        self._lock = threading.Lock()
        self._cached: _Cached | None = None

    def invalidate(self) -> None:
        with self._lock:
            self._cached = None

    async def _load(self) -> _Cached:
        from app.ai.embeddings.space_repository import load_active_kb
        from app.infrastructure.persistence.engine import get_engine

        async with get_engine().connect() as conn:
            active = await load_active_kb(conn)
        return _Cached(
            at=time.monotonic(),
            space=active.space if active else None,
            version_id=active.version_id if active else None,
            version_number=active.version_number if active else None,
        )

    async def _current(self) -> _Cached:
        with self._lock:
            cached = self._cached
        if cached is not None and (time.monotonic() - cached.at) < self._ttl:
            return cached
        fresh = await self._load()
        with self._lock:
            self._cached = fresh
        return fresh

    async def check(self) -> EmbeddingSpace:
        """Return the runtime space, or raise ``IncompatibleEmbeddingSpaceError``.

        An unreadable active KB is deliberately NOT fatal here: the retrieval path performs
        its own active-version resolution and will abstain safely on its own. Raising would
        convert a transient database blip into a hard error, which is a worse outcome than
        an honest abstention.
        """
        runtime = runtime_embedding_space()
        try:
            cached = await self._current()
        except Exception as exc:
            _log.warning(
                "ai.embedding_space.check_unavailable",
                extra={
                    "event": "ai.embedding_space.check_unavailable",
                    "error_type": type(exc).__name__,
                },
            )
            return runtime

        if cached.version_id is None:
            return runtime  # no active KB — retrieval abstains on its own

        if not runtime.is_compatible_with(cached.space):
            _log.error(
                "ai.embedding_space.mismatch",
                extra={
                    "event": "ai.embedding_space.mismatch",
                    "runtime_space_id": runtime.space_id,
                    "active_space_id": cached.space.space_id if cached.space else None,
                    "kb_version": cached.version_number,
                },
            )
            raise IncompatibleEmbeddingSpaceError(runtime, cached.space)
        return runtime


_guard = EmbeddingSpaceGuard()


def get_embedding_space_guard() -> EmbeddingSpaceGuard:
    return _guard


__all__ = [
    "DEFAULT_TTL_SECONDS",
    "EmbeddingSpaceGuard",
    "get_embedding_space_guard",
]
