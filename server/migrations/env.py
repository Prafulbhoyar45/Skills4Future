"""Alembic migration environment (EDD §4/§8, async-aware).

Design:
* **Metadata source of truth** is ``Base.metadata`` — importing ``app...models`` pulls
  in every entity so autogenerate sees the full schema.
* **URL from validated Settings** (not alembic.ini) — password is vault-injected in
  prod (SIDA §5). We use the sync psycopg driver for migrations (simpler, robust).
* **pgvector aware:** the ``vector`` type is registered so autogenerate handles
  Embedding columns correctly.
* ``compare_type`` / ``compare_server_default`` on for accurate diffs.
"""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.config import get_settings

# Import the aggregated metadata (all models) — MUST import the package so every
# entity is registered on Base.metadata.
from app.infrastructure.persistence.models import Base  # noqa: E402

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _database_url() -> str:
    # Sync driver for migrations; async driver is used by the app at runtime.
    return get_settings().database.dsn(driver="psycopg")


def run_migrations_offline() -> None:
    """Emit SQL without a DBAPI connection (--sql mode)."""
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations against a live connection."""
    section = config.get_section(config.config_ini_section, {})
    section["sqlalchemy.url"] = _database_url()
    connectable = engine_from_config(
        section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
