# Database Guide (Phase 2.2)

The persistence layer implements the **Enterprise Database Design (EDD)** exactly. It
lives under `server/app/infrastructure/persistence/` (LLD §2.3) with migrations in
`server/migrations/`.

## Stack

- **PostgreSQL 16 + pgvector** (EDD §5) — one store for relational data + embeddings,
  enabling metadata-pre-filter-before-ANN (a security + performance control).
- **SQLAlchemy 2.x** (typed `Mapped[...]` style), async via **psycopg 3**.
- **Alembic** for migrations.

## Module map

| Path | Purpose |
|------|---------|
| `persistence/base.py` | Declarative `Base` + constraint naming convention |
| `persistence/mixins.py` | UUID PK, timestamps, soft-delete, version, audit, tenant |
| `persistence/enums.py` | All EDD enumerations |
| `persistence/types.py` | `pg_enum` helper (named native enums) |
| `persistence/engine.py` | Async engine, session factory, pooling, replica hook |
| `persistence/health.py` | Health probe (connectivity + pgvector) |
| `persistence/models/` | All EDD entities (one module per domain) |
| `persistence/repositories/` | **Generic** Base/Read/Write + query primitives |
| `persistence/seeds/` | Idempotent reference-data seeds |
| `persistence/security.py` | RLS/role placeholders (EDD §14) |
| `migrations/` | Alembic env + versions |

## What Phase 2.2 does NOT include

No business repositories, services, DI wiring, FastAPI, auth, AI, or ingestion logic —
by design. This is the persistence foundation only.

## Guides

- [Schema Guide](schema-guide.md) — entities & relationships
- [Repository Guide](repository-guide.md) — generic repositories
- [Performance Guide](performance-guide.md) — pooling, indexes, partitioning
- [Naming Standards](naming-standards.md)
- [Security Guide](security-guide.md) — RLS/roles/encryption posture
- [Migrations](../../server/migrations/README.md) — Alembic usage & baseline
