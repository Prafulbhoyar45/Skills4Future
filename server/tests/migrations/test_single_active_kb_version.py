"""Structural single-active-KB-version invariant (ARB blocker C-1).

The audit demonstrated that two KB versions could be activated simultaneously, because
`ix_kb_versions_active` was not unique. Two independent resolvers then selected arbitrarily
(`.first()` / `LIMIT 1`, neither ordered), so embedding-space validation could pass against
one version while retrieval read another.

These tests pin the fix at the level it must hold: the **database**, not application code.
They are DB-gated for the same reason the schema-reproducibility tests are — the invariant
is a property of PostgreSQL, and asserting it against anything else would prove nothing.
"""

from __future__ import annotations

import os

import pytest
from sqlalchemy import create_engine, text

RUN_DB = os.getenv("S4F_RUN_DB_TESTS", "").lower() == "true"

pytestmark = pytest.mark.skipif(
    not RUN_DB, reason="DB tests disabled (set S4F_RUN_DB_TESTS=true with a live Postgres)"
)

INDEX = "uq_kb_versions_single_active_per_tenant"


@pytest.fixture
def engine():
    from app.config import get_settings

    eng = create_engine(get_settings().database.dsn(driver="psycopg"), future=True)
    yield eng
    eng.dispose()


def test_unique_partial_index_exists_and_is_unique(engine):
    with engine.connect() as conn:
        indexdef = conn.execute(
            text("SELECT indexdef FROM pg_indexes WHERE indexname = :n"), {"n": INDEX}
        ).scalar()

    assert indexdef is not None, "the single-active invariant index is missing"
    assert "UNIQUE INDEX" in indexdef
    assert "is_active" in indexdef, "index must be partial on is_active"


def test_nulls_not_distinct_is_set(engine):
    """Essential: tenant_id is nullable and every current row is NULL.

    With default NULLS DISTINCT, unlimited NULL-tenant rows could all be active and the
    constraint would enforce nothing at all.
    """
    with engine.connect() as conn:
        nulls_not_distinct = conn.execute(
            text(
                "SELECT indnullsnotdistinct FROM pg_index i "
                "JOIN pg_class c ON c.oid = i.indexrelid WHERE c.relname = :n"
            ),
            {"n": INDEX},
        ).scalar()

    assert nulls_not_distinct is True


def test_second_active_version_is_rejected_by_the_database(engine):
    """The proof the audit demanded: two active versions must be impossible to commit."""
    from sqlalchemy.exc import IntegrityError

    with engine.connect() as conn:
        inactive = conn.execute(
            text("SELECT version_number FROM kb_versions WHERE NOT is_active LIMIT 1")
        ).scalar()
    if inactive is None:
        pytest.skip("no inactive KB version available to attempt a second activation")

    with pytest.raises(IntegrityError) as exc, engine.begin() as conn:  # rolled back on raise
        conn.execute(
            text("UPDATE kb_versions SET is_active = true WHERE version_number = :v"),
            {"v": inactive},
        )

    assert INDEX in str(exc.value)


def test_exactly_one_active_version_remains(engine):
    """The failed attempt above must leave the database untouched."""
    with engine.connect() as conn:
        active = conn.execute(text("SELECT count(*) FROM kb_versions WHERE is_active")).scalar()

    assert active == 1


def test_activation_swap_within_one_transaction_still_works(engine):
    """The invariant must not break the documented atomic cutover procedure."""
    with engine.connect() as conn:
        current = conn.execute(
            text("SELECT version_number FROM kb_versions WHERE is_active")
        ).scalar()
        target = conn.execute(
            text("SELECT version_number FROM kb_versions WHERE NOT is_active LIMIT 1")
        ).scalar()
    if target is None:
        pytest.skip("no alternative version to swap to")

    with engine.begin() as conn:
        conn.execute(text("UPDATE kb_versions SET is_active = false WHERE is_active"))
        conn.execute(
            text("UPDATE kb_versions SET is_active = true WHERE version_number = :v"),
            {"v": target},
        )
        swapped = conn.execute(
            text("SELECT version_number FROM kb_versions WHERE is_active")
        ).scalar()
        assert swapped == target
        # restore, still inside the same transaction
        conn.execute(text("UPDATE kb_versions SET is_active = false WHERE is_active"))
        conn.execute(
            text("UPDATE kb_versions SET is_active = true WHERE version_number = :v"),
            {"v": current},
        )

    with engine.connect() as conn:
        restored = conn.execute(
            text("SELECT version_number FROM kb_versions WHERE is_active")
        ).scalar()
    assert restored == current
