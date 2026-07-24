# Performance Guide (EDD §11–§12)

## Connection pooling (`persistence/engine.py`)

Configured from `DatabaseSettings` (env `S4F_DB_*`):

| Setting | Default | Purpose |
|---------|---------|---------|
| `pool_size` | 10 | Steady-state connections |
| `max_overflow` | 20 | Burst headroom |
| `pool_timeout_seconds` | 30 | Wait before failing to acquire |
| `pool_recycle_seconds` | 1800 | Recycle to avoid stale conns |
| `pool_pre_ping` | true | Validate before use |
| `statement_timeout_ms` | 30000 | Server-side runaway-query guard (set per connection) |

Separate pools for OLTP vs. read/analytics are added when the read replica is
provisioned (`read_replica_host` + `get_read_engine()`).

## Indexes (EDD §5, §11)

- **B-tree**: PKs, FKs, timestamps, lookups.
- **Composite**: `chunk_metadata (language, effective_date, expiry_date)`;
  `messages (chat_session_id, sequence)`; analytics `(metric, dimensions_hash, period_start)`.
- **Partial**: active sessions/api-keys, active KB version (shrinks hot indexes).
- **GIN**: `chunk_metadata.role_scopes` (role membership pre-filter), `tags`.
- **HNSW (pgvector)**: `embeddings.vector` with `vector_cosine_ops`, `m=16,
  ef_construction=64` — primary ANN index (read-heavy chat). IVFFlat is the documented
  large-corpus alternative (EDD §5).

## Partitioning (EDD §4) — placeholders

High-volume, time-ordered tables are **range-partitioned by `created_at`** in
production: `messages`, `audit_logs`, `provider_usage`, `retrieval_logs`,
`analytics_rollups` (by `period_start`). SQLAlchemy models the logical table;
partition DDL is applied via **manually-authored migrations** (Alembic does not
autogenerate declarative partitioning). Archival = partition detach → cold storage.

> Phase 2.2 ships the logical tables; live partition creation is a dedicated migration
> in the DB finalization/Infra phase. This is standard practice and not an architecture
> change.

## Prepared statements

psycopg 3 uses server-side prepared statements automatically for repeated queries.
No app-level configuration needed; avoid dynamically-built SQL to keep plans cacheable.

## VACUUM / ANALYZE guidance

- Rely on **autovacuum** (default). For very-high-churn partitioned tables, tune
  `autovacuum_vacuum_scale_factor` lower per-table in a migration when volume warrants.
- Run `ANALYZE` after large bulk ingests/reindexes so the planner has fresh stats
  (the ingestion worker triggers this in a later phase).

## Read replicas (EDD §11)

`get_read_engine()` returns the replica engine when `S4F_DB_READ_REPLICA_HOST` is set,
else falls back to primary — read-path code can always target it unconditionally.
