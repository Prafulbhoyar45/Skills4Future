# Local PostgreSQL → Neon Migration Report — 2026-07-25

Migrated the entire local database into Neon with `pg_dump`/`pg_restore`, preserving everything exactly.
**No embeddings regenerated, no KB rebuilt.** All figures are executed evidence.

## Approach (safest production method)
- **Cross-version:** local **PostgreSQL 16** (pgvector 0.8.5) → Neon **PostgreSQL 18.4** (pgvector 0.8.1).
  Used a **postgres:18 client** so the newer `pg_dump` dumps the older server and `pg_restore` targets pg18
  natively.
- **Format:** custom (`-Fc`) dump, `--no-owner --no-acl` (Neon uses `neondb_owner`, not the local `s4f`).
- **Endpoint discipline:** restored via Neon's **DIRECT** (non-pooled) endpoint (DDL/COPY/index builds);
  the application runtime uses the **POOLED** endpoint. Migrations always use direct.
- **Non-destructive:** the local database was untouched (read-only dump); it remains the rollback source.
- Local was at Alembic head (`6290a431c4ac`) before dump — no pending migrations.

## Restore result
`pg_restore` exit **0**, **zero errors/warnings**. The pgvector extension pre-existed on Neon (dump uses
`CREATE EXTENSION IF NOT EXISTS`); HNSW indexes were rebuilt from the vector data during restore.

## Parity verification — local vs Neon (IDENTICAL)

### Row counts — all 34 tables identical
Exact `count(*)` per table (via `query_to_xml`, not estimates) on both sides → **diff empty**. Highlights:
`users=22 · auth_credentials=4 · roles=5 · permissions=10 · role_permissions=25 · user_roles=4 ·
kb_versions=4 · documents=35 · document_versions=62 · chunks=466 · chunk_metadata=466 · embeddings=597 ·
citations=952 · messages=676 · chat_sessions=510 · audit_logs=687 · system_configuration=4`.

### Vectors / pgvector
| Metric | Local | Neon |
|---|---|---|
| embeddings total | 597 | **597** |
| Gemini `vector` (1536) | 466 | **466** |
| bge-m3 `vector_1024` (1024) | 131 | **131** |
| stored dims (`vector` / `vector_1024`) | 1536 / 1024 | **1536 / 1024** |

### Indexes, constraints, extensions
| Item | Local | Neon |
|---|---|---|
| Total public indexes | 112 | **112** |
| HNSW `ix_embeddings_vector_hnsw` | `hnsw (vector vector_cosine_ops) m=16, ef_construction=64` | **identical** |
| HNSW `ix_embeddings_vector_1024_hnsw` | `hnsw (vector_1024 …) m=16, ef=64` | **identical** |
| `ck_embeddings_exactly_one_vector_space` | present | **present** |
| `uq_embeddings_chunk_id_embed_model_version` | present | **present** |
| `fk_embeddings_chunk_id_chunks` + PK + NOT NULLs | present | **present** |
| Extension `vector` | 0.8.5 | 0.8.1 (compatible — data & HNSW opclass identical) |
| Active KB provenance | gemini / 1536 | **gemini / 1536** |

The only difference is the pgvector **patch** version (Neon offers 0.8.1); the vector data format and the
HNSW `vector_cosine_ops` opclass are identical, so it's functionally equivalent.

## Functional verification (temporary server pointed at Neon pooled endpoint)
| Check | Result |
|---|---|
| Health `/health`, `/ready` | 200 |
| **Login** (migrated `auth_credentials`) | ✅ trainer + admin authenticate |
| **Chat + citations** (Neon pgvector → Gemini 1536 → Groq) | ✅ `answered · knowledge_base` — 6 and 5 citations, conf 0.88 / 0.76 |
| **Gemini embeddings intact** | ✅ retrieval returns correct grounded chunks |
| Analytics | `db=ok · vectors=597 · kb_v=4 · embed=gemini/gemini-embedding-001` |
| Pooler prepared-statements | ✅ verified (parameterized queries succeed on the PgBouncer pooler) |

The temporary server was removed after validation. **No Docker Compose changes were made** (local/prod
separation is the next step, as agreed).

## Preservation checklist (all ✅)
tables · constraints · indexes · pgvector data · HNSW indexes · Gemini (1536) embeddings · bge-m3 (1024)
embeddings · users · authentication data · KB documents & versions · provenance · analytics
(chat_sessions/messages/citations/audit_logs) · configuration tables.

## Connection configuration (in git-ignored `server/.env`)
Runtime = **pooled** endpoint; SSL via `PGSSLMODE=require` + `PGCHANNELBINDING=require`;
`S4F_DB_POOL_PRE_PING=true`. Migrations/DDL = **direct** endpoint (drop `-pooler` from the host).

## Is Neon production-ready?
**Yes — the data and connection layers are production-ready and fully validated.** Login, chat, and
citations work against Neon; every table, index, constraint, and vector matches local exactly.

Operational notes before serving live 24/7 traffic (not blockers, but decisions):
1. **Neon Free tier auto-suspends after ~5 min idle** → the first request after idle pays a cold-start
   (~few hundred ms to a couple seconds). For a steady service, use a **Neon paid plan** (no suspend) or a
   lightweight keep-alive ping. `pool_pre_ping=true` already avoids stale-connection errors.
2. **Use the pooled endpoint for the app, the direct endpoint for migrations** (configured).
3. **Free-tier limits** (storage, compute-hours, connections) apply — size the plan to expected load.
4. Gemini/Groq free-tier limits are unchanged by this migration.
5. `server/.env` holds the Neon credentials and is git-ignored — keep them in a secret manager for the
   real deployment; rotate if they were ever shared.

## Rollback
The local database is unchanged. To revert, restore the previous `S4F_DB_*` block in `server/.env`
(kept commented) — or re-point to local. No data was lost or mutated on either side.
