# Migrations (Alembic)

Migration foundation for the persistence layer (EDD §4/§8).

## How it is wired

- `alembic.ini` — tool config only (no DB URL).
- `env.py` — sources the DB URL from validated `Settings` (fail-fast, vault password
  in prod, SIDA §5), targets `Base.metadata` (all models), pgvector-aware, `compare_type` on.
- `versions/0001_enable_extensions.py` — enables the `vector` extension (EDD §5).

## Generating the baseline schema

The full schema baseline (all tables, enums, indexes) is produced by **autogenerate**
on top of `0001` — this keeps the migration in lockstep with the ORM models (single
source of truth) rather than hand-drifting DDL.

```bash
# from server/ , with deps installed and a database reachable (docker compose up -d db)
alembic upgrade head                                   # applies 0001 (extensions)
alembic revision --autogenerate -m "baseline schema"   # generates 0002 baseline
# review the generated file, then:
alembic upgrade head
```

> **Why not commit a hand-written baseline now?** Autogenerate must run against a live
> PostgreSQL with the models installed. In an offline/foundation environment we ship
> the extensions migration + this documented process. The baseline is committed on the
> first networked run (Phase 2.2 finalization / CI with a Postgres service).

## Naming conventions

- Revision files: `YYYYMMDD_HHMM_<rev>_<slug>.py` (see `alembic.ini file_template`).
- Constraint/index names follow the metadata naming convention in
  `app/infrastructure/persistence/base.py` (stable, predictable, EDD §17).

## Migration strategy (EDD §4/§8)

- **Forward-only in production;** every migration has a working `downgrade()` for
  lower environments and emergency rollback.
- **Additive-first:** prefer additive changes; destructive changes are gated and reviewed.
- **Partitioning:** high-volume tables (messages, audit_logs, provider_usage,
  retrieval_logs, analytics_rollups) are range-partitioned by time in production.
  Autogenerate creates the base tables; partition DDL is applied via **manually-authored
  migrations** (documented placeholders — this is standard, as Alembic does not
  autogenerate declarative partitioning). See `docs/database/performance-guide.md`.
- **RLS & DB roles** (EDD §14) are applied via dedicated migrations in the security step.

## Rollback

```bash
alembic downgrade -1        # one step back
alembic downgrade <rev>     # to a specific revision
```

Restore-from-backup + PITR is the disaster path (EDD §12) — see the DR runbook.
