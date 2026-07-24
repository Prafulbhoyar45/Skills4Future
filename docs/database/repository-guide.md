# Repository Guide (AICD §8, LLD §4)

Phase 2.2 provides **generic** repositories only. Business repositories
(UserRepository, ChatRepository, KnowledgeRepository, …) subclass these in the Backend
phase — none exist yet.

## Types

| Class | Responsibility |
|-------|----------------|
| `ReadRepository[M]` | `get`, `list`, `count`, `exists` (may target the read replica) |
| `WriteRepository[M]` | `add`, `add_all`, `delete` (hard), `soft_delete` |
| `BaseRepository[M]` | Both — the default base |

## Query primitives (`repositories/query.py`)

- `Pagination` — cursor-based (AICD §3) with bounded offset fallback; `bounded_limit()`
  prevents unbounded scans (EDD §11).
- `SortSpec` / `SortDirection` — `sort=field:asc|desc`; unknown fields ignored (never
  trust raw field names).
- `Specification` — composable filters (`&`, `|`, `~`) via `to_expression()`. Building
  blocks: `AttributeEquals`, `NotDeleted`.

## Transaction model (EDD §13)

Repositories operate within an **ambient transaction** owned by the session/unit-of-work
(`engine.get_session`). They do **not** commit implicitly — the caller (a use-case, in a
later phase) controls the transaction boundary. This keeps repositories composable and
avoids partial commits.

## Example (illustrative — business repos are a later phase)

```python
repo = BaseRepository(session, User)
page = await repo.list(
    spec=NotDeleted(User.deleted_at) & AttributeEquals(User.is_active, True),
    sort=[SortSpec("created_at", SortDirection.DESC)],
    pagination=Pagination(limit=25),
)
```

## Rules

- No business logic in repositories (mapping/query only — LLD §4).
- Role/tenant scoping is applied via specifications + RLS (EDD §14), not ad hoc.
- `AuditRepository` (later) is **append + read only** — no update/delete (EDD §10).
