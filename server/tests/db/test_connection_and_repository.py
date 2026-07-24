"""Connection, health, repository, and seed tests (Phase 2.2).

All are ``@pytest.mark.db`` — they run only against a live PostgreSQL (skipped
otherwise, see conftest). They exercise the FOUNDATION (connectivity, pgvector,
generic repository CRUD, seed idempotency) — NOT business logic.
"""

from __future__ import annotations

import pytest


@pytest.mark.db
async def test_health_reports_connected_and_pgvector(db_session) -> None:  # type: ignore[no-untyped-def]
    from app.infrastructure.persistence.health import check_database_health

    health = await check_database_health()
    # In CI the primary engine points at the test DB.
    assert health.connected is True
    assert health.pgvector_available is True


@pytest.mark.db
async def test_generic_repository_crud(db_session) -> None:  # type: ignore[no-untyped-def]
    from app.infrastructure.persistence.models import Tenant
    from app.infrastructure.persistence.repositories import (
        AttributeEquals,
        BaseRepository,
    )

    repo: BaseRepository[Tenant] = BaseRepository(db_session, Tenant)
    tenant = repo.add(Tenant(name="Acme", slug="acme"))
    await db_session.flush()

    fetched = await repo.get(tenant.id)
    assert fetched is not None
    assert fetched.slug == "acme"

    count = await repo.count(spec=AttributeEquals(Tenant.slug, "acme"))
    assert count == 1


@pytest.mark.db
async def test_seed_reference_data_is_idempotent(db_session) -> None:  # type: ignore[no-untyped-def]
    from sqlalchemy import func, select

    from app.infrastructure.persistence.models import Permission, Role
    from app.infrastructure.persistence.seeds import seed_reference_data

    await seed_reference_data(db_session)
    await seed_reference_data(db_session)  # run twice — must not duplicate

    role_count = (await db_session.execute(select(func.count()).select_from(Role))).scalar_one()
    perm_count = (
        await db_session.execute(select(func.count()).select_from(Permission))
    ).scalar_one()
    assert role_count == 5  # four SRS roles + reserved support agent
    assert perm_count >= 8
