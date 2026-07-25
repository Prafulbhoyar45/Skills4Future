"""Runtime embedding-space guard — every rejection path (ARB blocker C-2).

The independent audit found this component at 44% coverage with `check()` entirely
uncovered: the enforcement path that prevents cross-space serving had never executed. The
happy path was demonstrated manually; the *rejection* path — the reason the component
exists — was not.

These tests exercise each way the guard must refuse, plus each way it must deliberately
NOT refuse (a transient database problem must not become a hard error, because retrieval
abstains safely on its own).
"""

from __future__ import annotations

import uuid
from contextlib import asynccontextmanager

import pytest

from app.ai.embeddings.space import (
    DistanceMetric,
    EmbeddingSpace,
    IncompatibleEmbeddingSpaceError,
    Normalization,
)
from app.ai.embeddings.space_guard import EmbeddingSpaceGuard
from app.ai.embeddings.space_repository import ActiveKnowledgeBase
from app.config import get_settings

GEMINI_1536 = EmbeddingSpace("gemini", "gemini-embedding-001", 1536)


@pytest.fixture(autouse=True)
def _runtime_is_gemini_1536(monkeypatch):
    monkeypatch.setenv("S4F_AI_EMBEDDING_PROVIDER", "gemini")
    monkeypatch.setenv("S4F_AI_EMBEDDING_MODEL", "gemini-embedding-001")
    monkeypatch.setenv("S4F_DB_EMBEDDING_DIMENSION", "1536")
    monkeypatch.setenv("S4F_DB_DISTANCE_METRIC", "cosine")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _active(space: EmbeddingSpace | None, *, version: int = 3) -> ActiveKnowledgeBase:
    return ActiveKnowledgeBase(
        version_id=uuid.uuid4(),
        version_number=version,
        space=space,
        space_source="recorded" if space else "unknown",
        chunk_count=131,
        embedding_count=131,
    )


def _guard_returning(monkeypatch, active, *, raises: Exception | None = None):
    """Install a guard whose database read yields `active` (or raises)."""
    import app.ai.embeddings.space_guard as guard_module

    class _Conn:
        pass

    class _Engine:
        @asynccontextmanager
        async def _cm(self):
            yield _Conn()

        def connect(self):
            return self._cm()

    import app.infrastructure.persistence.engine as engine_module

    monkeypatch.setattr(engine_module, "get_engine", lambda: _Engine())

    async def _load_active_kb(_conn):
        if raises is not None:
            raise raises
        return active

    monkeypatch.setattr(
        "app.ai.embeddings.space_repository.load_active_kb", _load_active_kb, raising=True
    )
    assert guard_module  # module imported for clarity
    return EmbeddingSpaceGuard(ttl_seconds=0.0)  # no caching between assertions


# ---------------------------------------------------------------- rejection paths
async def test_rejects_wrong_provider(monkeypatch):
    guard = _guard_returning(
        monkeypatch, _active(EmbeddingSpace("openai", "gemini-embedding-001", 1536))
    )

    with pytest.raises(IncompatibleEmbeddingSpaceError) as exc:
        await guard.check()

    assert "refusing to serve" in str(exc.value).lower()


async def test_rejects_wrong_model(monkeypatch):
    guard = _guard_returning(
        monkeypatch, _active(EmbeddingSpace("gemini", "text-embedding-3-small", 1536))
    )

    with pytest.raises(IncompatibleEmbeddingSpaceError):
        await guard.check()


async def test_rejects_wrong_dimension(monkeypatch):
    guard = _guard_returning(
        monkeypatch, _active(EmbeddingSpace("gemini", "gemini-embedding-001", 1024))
    )

    with pytest.raises(IncompatibleEmbeddingSpaceError):
        await guard.check()


async def test_rejects_wrong_distance_metric(monkeypatch):
    guard = _guard_returning(
        monkeypatch,
        _active(EmbeddingSpace("gemini", "gemini-embedding-001", 1536, DistanceMetric.L2)),
    )

    with pytest.raises(IncompatibleEmbeddingSpaceError):
        await guard.check()


async def test_rejects_wrong_normalization(monkeypatch):
    guard = _guard_returning(
        monkeypatch,
        _active(
            EmbeddingSpace("gemini", "gemini-embedding-001", 1536, normalization=Normalization.NONE)
        ),
    )

    with pytest.raises(IncompatibleEmbeddingSpaceError):
        await guard.check()


async def test_rejects_missing_space_metadata(monkeypatch):
    """A KB whose space cannot be determined must be refused, never assumed compatible."""
    guard = _guard_returning(monkeypatch, _active(None))

    with pytest.raises(IncompatibleEmbeddingSpaceError):
        await guard.check()


async def test_rejection_message_names_both_spaces(monkeypatch):
    """An operator must be able to act on the error without reading source."""
    guard = _guard_returning(
        monkeypatch, _active(EmbeddingSpace("openai", "text-embedding-3-small", 1536))
    )

    with pytest.raises(IncompatibleEmbeddingSpaceError) as exc:
        await guard.check()

    message = str(exc.value)
    assert "gemini-embedding-001" in message
    assert "text-embedding-3-small" in message


# ---------------------------------------------------------------- acceptance paths
async def test_accepts_identical_space(monkeypatch):
    guard = _guard_returning(monkeypatch, _active(GEMINI_1536))

    space = await guard.check()

    assert space.space_id == GEMINI_1536.space_id


async def test_passes_through_when_no_active_kb(monkeypatch):
    """Retrieval resolves the active version itself and abstains safely — do not hard-fail."""
    guard = _guard_returning(monkeypatch, None)

    space = await guard.check()

    assert space.space_id == GEMINI_1536.space_id


async def test_database_failure_does_not_become_a_hard_error(monkeypatch):
    """A transient DB blip must not convert an honest abstention into a 500."""
    guard = _guard_returning(monkeypatch, None, raises=RuntimeError("connection reset"))

    space = await guard.check()

    assert space.space_id == GEMINI_1536.space_id


# ---------------------------------------------------------------- caching behaviour
async def test_cache_is_used_within_ttl(monkeypatch):
    calls = {"n": 0}
    active = _active(GEMINI_1536)

    import app.infrastructure.persistence.engine as engine_module

    class _Engine:
        @asynccontextmanager
        async def _cm(self):
            yield object()

        def connect(self):
            return self._cm()

    monkeypatch.setattr(engine_module, "get_engine", lambda: _Engine())

    async def _load(_conn):
        calls["n"] += 1
        return active

    monkeypatch.setattr("app.ai.embeddings.space_repository.load_active_kb", _load)

    guard = EmbeddingSpaceGuard(ttl_seconds=60.0)
    await guard.check()
    await guard.check()
    await guard.check()

    assert calls["n"] == 1, "guard must not query the database on every request"

    guard.invalidate()
    await guard.check()
    assert calls["n"] == 2, "invalidate() must force a refresh"
