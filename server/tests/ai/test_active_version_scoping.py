"""RC3 TASK 5: `is_active` must gate retrieval (immutable-version activation + rollback).

Before this change `filters.py` only applied a version predicate when the caller pinned one, and
the chat path passed ``None`` — so archived versions stayed searchable, publishing a new KB version
had no runtime effect, and rollback was meaningless. These tests lock the corrected behaviour in.
"""

from __future__ import annotations

import uuid

import pytest

from app.ai.contracts import RetrievalFilter
from app.ai.retrieval.filters import build_conditions
from app.infrastructure.persistence.enums import RoleType


@pytest.mark.unit
def test_pinned_version_produces_a_version_predicate() -> None:
    version = uuid.uuid4()
    flt = RetrievalFilter(role=RoleType.TRAINER, language=None, kb_version_id=version)
    rendered = " ".join(str(c) for c in build_conditions(flt))
    assert "kb_version_id" in rendered


@pytest.mark.unit
def test_unpinned_filter_has_no_version_predicate_by_itself() -> None:
    """The filter builder is unchanged; scoping is applied by the store (documented behaviour)."""
    flt = RetrievalFilter(role=RoleType.TRAINER, language=None, kb_version_id=None)
    rendered = " ".join(str(c) for c in build_conditions(flt))
    assert "kb_version_id" not in rendered


@pytest.mark.unit
async def test_store_scopes_to_active_version_when_unpinned() -> None:
    """VectorStore must inject the active version when the caller did not pin one."""
    from app.ai.retrieval.vector_store import VectorStore

    active = uuid.uuid4()
    captured: dict[str, object] = {}

    class _FakeSession:
        async def execute(self, stmt):  # type: ignore[no-untyped-def]
            captured.setdefault("statements", []).append(stmt)  # type: ignore[union-attr]

            class _R:
                def scalars(self_inner):  # type: ignore[no-untyped-def]
                    class _S:
                        def first(self_s):  # type: ignore[no-untyped-def]
                            return active
                    return _S()

                def all(self_inner):  # type: ignore[no-untyped-def]
                    return []
            return _R()

    store = VectorStore(_FakeSession())  # type: ignore[arg-type]
    flt = RetrievalFilter(role=RoleType.TRAINER, language=None, kb_version_id=None)
    result = await store.similarity_search([0.0] * 8, flt, top_k=3)
    assert result == []
    # the second statement is the ANN query; it must carry the active-version predicate
    rendered = str(captured["statements"][-1])  # type: ignore[index]
    assert "kb_version_id" in rendered, "active version was not applied as a pre-filter"


@pytest.mark.unit
async def test_explicit_version_is_not_overridden() -> None:
    """Diagnostics/back-fills that pin a version must still control the scope."""
    from app.ai.retrieval.vector_store import VectorStore

    pinned = uuid.uuid4()
    seen: list[object] = []

    class _FakeSession:
        async def execute(self, stmt):  # type: ignore[no-untyped-def]
            seen.append(stmt)

            class _R:
                def scalars(self_inner):  # type: ignore[no-untyped-def]
                    raise AssertionError("active-version lookup must NOT run when pinned")

                def all(self_inner):  # type: ignore[no-untyped-def]
                    return []
            return _R()

    store = VectorStore(_FakeSession())  # type: ignore[arg-type]
    flt = RetrievalFilter(role=RoleType.TRAINER, language=None, kb_version_id=pinned)
    await store.similarity_search([0.0] * 8, flt, top_k=3)
    assert str(pinned) in str(seen[-1]) or "kb_version_id" in str(seen[-1])
