"""Per-query diagnostic record (operational observability — no pipeline change).

During the 2026-07-24 outage the only runtime signal was ``ai.retrieval.failed``, logged
with no cause. Establishing *why* every query abstained needed hours of manual isolation:
which provider failed, at which stage, against which KB version, and whether retrieval had
returned anything at all were all invisible.

This module collects one structured record per query and emits it as a single log event.
It is populated by transparent proxies installed at the dependency-injection boundary, so
no graph node, retriever, prompt or provider had to change to produce it.

**Never records the query text or any credential.** The record carries a query id for
correlation, not user content.
"""

from __future__ import annotations

import time
import uuid
from contextvars import ContextVar
from dataclasses import dataclass, field

from app.logging import LogChannel, get_logger

_log = get_logger(LogChannel.APPLICATION)

_current: ContextVar[QueryDiagnostics | None] = ContextVar("query_diagnostics", default=None)


@dataclass
class QueryDiagnostics:
    """One query's operational facts. No user content, no secrets."""

    query_id: str
    started_at: float = field(default_factory=time.perf_counter)

    embedding_provider: str | None = None
    embedding_space_id: str | None = None
    generation_provider: str | None = None
    generation_model: str | None = None

    kb_version_id: str | None = None
    retrieved_chunks: int | None = None
    reranked_chunks: int | None = None

    retrieval_ms: float | None = None
    generation_ms: float | None = None
    total_ms: float | None = None

    provider_failures: list[dict[str, str]] = field(default_factory=list)

    outcome: str | None = None
    abstention_reason: str | None = None
    answer_source: str | None = None
    confidence: float | None = None
    citations: int | None = None

    def note_retrieval(self, *, ms: float, count: int | None) -> None:
        self.retrieval_ms = round(ms, 2)
        self.retrieved_chunks = count

    def note_generation(self, *, ms: float, model: str | None = None) -> None:
        self.generation_ms = round(ms, 2)
        if model:
            self.generation_model = model

    def note_provider_failure(self, *, role: str, provider: str, kind: str) -> None:
        self.provider_failures.append({"role": role, "provider": provider, "kind": kind})

    def as_dict(self) -> dict[str, object]:
        return {
            "query_id": self.query_id,
            "kb_version_id": self.kb_version_id,
            "embedding_provider": self.embedding_provider,
            "embedding_space_id": self.embedding_space_id,
            "generation_provider": self.generation_provider,
            "generation_model": self.generation_model,
            "retrieved_chunks": self.retrieved_chunks,
            "reranked_chunks": self.reranked_chunks,
            "retrieval_ms": self.retrieval_ms,
            "generation_ms": self.generation_ms,
            "total_ms": self.total_ms,
            "provider_failures": self.provider_failures,
            "provider_failure_count": len(self.provider_failures),
            "outcome": self.outcome,
            "abstention_reason": self.abstention_reason,
            "answer_source": self.answer_source,
            "confidence": self.confidence,
            "citations": self.citations,
        }


def start_query_diagnostics(query_id: str | None = None) -> QueryDiagnostics:
    diag = QueryDiagnostics(query_id=query_id or str(uuid.uuid4()))
    _current.set(diag)
    return diag


def current_diagnostics() -> QueryDiagnostics | None:
    return _current.get()


def note_provider_failure(role: str, provider: str, kind: str) -> None:
    """Called from the provider status registry; a no-op outside a query context."""
    diag = _current.get()
    if diag is not None:
        diag.note_provider_failure(role=role, provider=provider, kind=kind)


def emit_query_diagnostics(diag: QueryDiagnostics) -> None:
    """Emit the completed record as one structured line."""
    diag.total_ms = round((time.perf_counter() - diag.started_at) * 1000, 2)
    payload = diag.as_dict()
    event = {"event": "ai.query.completed", **payload}
    if diag.provider_failures or diag.outcome == "abstained":
        _log.warning("ai.query.completed", extra=event)
    else:
        _log.info("ai.query.completed", extra=event)
    _current.set(None)


__all__ = [
    "QueryDiagnostics",
    "current_diagnostics",
    "emit_query_diagnostics",
    "note_provider_failure",
    "start_query_diagnostics",
]
