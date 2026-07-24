# Database Naming Standards (EDD §17, LLD §16)

## Tables
- `snake_case`, **plural** (`users`, `chat_sessions`, `chunk_metadata`).
- Association tables: `<a>_<b>` (`role_permissions`, `user_roles`).

## Columns
- `snake_case`. FKs: `<referenced_singular>_id` (`user_id`, `kb_version_id`).
- Timestamps: `created_at`, `updated_at`, `deleted_at`, `<action>_at` (`approved_at`).
- Booleans: `is_*` / `<verb>_*` (`is_active`, `enabled`, `pool_pre_ping`).

## Constraints & indexes (auto-generated names)
Driven by the metadata naming convention in `persistence/base.py` (stable, Alembic-safe):

| Kind | Pattern |
|------|---------|
| Primary key | `pk_<table>` |
| Foreign key | `fk_<table>_<column>_<referred_table>` |
| Unique | `uq_<table>_<cols>` |
| Index | `ix_<table>_<cols>` |
| Check | `ck_<table>_<name>` |

Explicit indexes/constraints use the same `ix_/uq_` prefixes for consistency.

## Enums
- Python: `PascalCase` class, `UPPER_SNAKE` members, `lower_snake` string **values**.
- PostgreSQL enum type name: `snake_case` matching the concept (`role_type`,
  `knowledge_lifecycle_state`).

## Alembic revisions
- File template `YYYYMMDD_HHMM_<rev>_<slug>.py`; message in imperative mood.

## Domain vocabulary (frozen)
Reuse architecture terms verbatim: `kb_version`, `chunk`, `embedding`, `citation`,
`retrieval_log`, `prompt_version`, `abstained`. Do not invent synonyms (LLD §16).
