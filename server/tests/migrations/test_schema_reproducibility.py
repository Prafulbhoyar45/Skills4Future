"""RC1 remediation C-2: the database schema MUST be reproducible from migrations alone.

Two layers of verification:

* **Offline (always runs)** — asserts the migration chain actually creates tables. This is the
  regression guard for the RC1 defect, where the only migration enabled an extension and created
  ZERO tables while the live database held 34.
* **Live (DB-gated)** — when ``S4F_RUN_DB_TESTS=true``, provisions a throwaway database, runs
  ``alembic upgrade head`` against it and asserts the full schema (including the pgvector HNSW
  index) materialises on a clean environment.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

MIGRATIONS = Path(__file__).resolve().parents[2] / "migrations" / "versions"
RUN_DB = os.getenv("S4F_RUN_DB_TESTS", "").lower() == "true"


def _migration_sources() -> list[str]:
    return [p.read_text(encoding="utf-8") for p in MIGRATIONS.glob("*.py")]


@pytest.mark.unit
def test_migrations_exist() -> None:
    assert list(MIGRATIONS.glob("*.py")), "no migration scripts found"


@pytest.mark.unit
def test_migrations_create_tables() -> None:
    """The RC1 blocker: migrations must CREATE the schema, not merely enable extensions."""
    creates = sum(len(re.findall(r"op\.create_table\(", src)) for src in _migration_sources())
    assert creates >= 30, (
        f"migration chain creates only {creates} tables — the schema is not reproducible "
        "from migrations (RC1 finding C-2)"
    )


@pytest.mark.unit
def test_core_rag_tables_are_migrated() -> None:
    """Core RAG entities must be present in the migration chain."""
    joined = "\n".join(_migration_sources())
    for table in ("documents", "document_versions", "chunks", "embeddings", "kb_versions"):
        # quote-style agnostic: `ruff format` may normalise '' -> "" in migration sources
        assert (f"'{table}'" in joined) or (
            f'"{table}"' in joined
        ), f"table '{table}' is not created by any migration"


@pytest.mark.unit
def test_vector_index_and_type_are_migrated() -> None:
    """pgvector column type + HNSW index must be reproducible (retrieval depends on them)."""
    joined = "\n".join(_migration_sources())
    assert "pgvector.sqlalchemy" in joined, "VECTOR column type missing from migrations"
    assert "import pgvector" in joined, "migration uses pgvector without importing it"
    assert "hnsw" in joined, "HNSW index missing from migrations"
    assert "vector_cosine_ops" in joined, "cosine operator class missing from migrations"


@pytest.mark.skipif(not RUN_DB, reason="DB tests disabled (set S4F_RUN_DB_TESTS=true)")
@pytest.mark.db
def test_clean_database_upgrade_materialises_schema() -> None:
    """End-to-end: a clean database + `alembic upgrade head` yields the full schema."""
    import subprocess
    import sys

    import sqlalchemy as sa

    from app.config import get_settings

    settings = get_settings()
    scratch = "s4f_migrate_ci"
    admin_url = settings.database.dsn(driver="psycopg").rsplit("/", 1)[0] + "/postgres"
    engine = sa.create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with engine.connect() as conn:
        conn.execute(sa.text(f"DROP DATABASE IF EXISTS {scratch}"))
        conn.execute(sa.text(f"CREATE DATABASE {scratch}"))

    env = {**os.environ, "S4F_DB_NAME": scratch}
    result = subprocess.run(  # noqa: S603 - fixed argv (sys.executable + alembic), no user input
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=str(Path(__file__).resolve().parents[2]),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, f"alembic upgrade failed: {result.stderr[-800:]}"

    scratch_url = settings.database.dsn(driver="psycopg").rsplit("/", 1)[0] + f"/{scratch}"
    scratch_engine = sa.create_engine(scratch_url)
    with scratch_engine.connect() as conn:
        tables = conn.execute(
            sa.text("SELECT count(*) FROM information_schema.tables WHERE table_schema='public'")
        ).scalar_one()
        hnsw = conn.execute(
            sa.text("SELECT indexdef FROM pg_indexes WHERE indexname='ix_embeddings_vector_hnsw'")
        ).scalar_one_or_none()
    scratch_engine.dispose()
    with engine.connect() as conn:
        conn.execute(sa.text(f"DROP DATABASE IF EXISTS {scratch}"))
    engine.dispose()

    assert tables >= 30, f"clean upgrade produced only {tables} tables"
    assert hnsw and "hnsw" in hnsw and "vector_cosine_ops" in hnsw, "HNSW index not created"
