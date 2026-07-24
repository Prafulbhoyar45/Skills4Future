# Dependency Injection Guide (LLD §12)

FastAPI's dependency system is the composition root. Providers live in
`app/api/deps/providers.py`.

| Dependency | Provides | Lifetime |
|------------|----------|----------|
| `SettingsDep` | Validated `Settings` singleton | singleton |
| `SessionDep` | Async DB session (commit/rollback) | scoped (per request) |
| `UnitOfWorkDep` | `UnitOfWork` bound to the request session | scoped |
| `get_repository_factory` | Factory → generic `BaseRepository[M]` | scoped |
| `LoggerDep` | Application-channel structured logger | per request |

## Patterns
- **Typed aliases** (`SettingsDep`, `SessionDep`, …) keep routes clean and self-documenting.
- **Transaction ownership** is the session/UoW, never the repository (LLD §4). Use-cases
  (later phases) open a UoW and commit once.
- **Overridable in tests** via `app.dependency_overrides` (standard FastAPI).

## Not here yet
Business-service dependencies and auth/identity dependencies (current user, RBAC) are
later phases — none exist in Phase 2.3.
