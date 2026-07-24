# Database Security Guide (EDD §14, SIDA §5–§6)

Phase 2.2 establishes **placeholders and contracts** — no live RLS policies or DB roles
are created yet (per phase constraints). They are applied via dedicated migrations in a
later step.

## Least-privilege database roles (`persistence/security.py`)

| Role | Grants (intended) |
|------|-------------------|
| `s4f_app_rw` | Read/write on business tables |
| `s4f_app_ro` | Read-only (retrieval/analytics read paths, replicas) |
| `s4f_ingestion_writer` | Write drafts/chunks/embeddings (ingestion workers) |
| `s4f_audit_appender` | **INSERT only** on `audit_logs` (no UPDATE/DELETE) |
| `s4f_analytics_ro` | Read-only on analytics rollups (PII-minimized) |

## Row-Level Security (EDD §14)

`RLS_ENABLED_TABLES` lists the tables that will carry RLS, keyed on `tenant_id`
(multi-tenant isolation) and, for content, on role scope. Enabling RLS without policies
default-denies, so **enable + policy are applied together** in the security migration —
not in Phase 2.2.

## Append-only audit (EDD §10)

`audit_logs` is append-only: no UPDATE/DELETE grants for any app role, enforced at the
grant layer and by the (later) `AuditRepository` being append+read only. Tamper-evidence
is provided by the `prev_hash`/`record_hash` chain columns.

## Encryption (EDD §14, SIDA §6)

At-rest encryption is provided by the managed storage layer + KMS (volume/tablespace +
backups) — **not** in the ORM. No sensitive plaintext is stored: credentials are hashed,
secrets live in the vault (SIDA §5). No application-level column encryption is required
in Phase 2.2; if a future sensitive field needs it, add a SQLAlchemy `TypeDecorator`.

## Secret hygiene

The DB password is a local, non-sensitive default in dev; in prod it is vault-injected
via `S4F_DB_PASSWORD` (SIDA §5). It never appears in `alembic.ini`, code, or logs.
