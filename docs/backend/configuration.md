# Backend Configuration Guide (LLD §9)

Typed, validated, fail-fast settings (`app/config/settings.py`), loaded once and
injected. All env vars are `S4F_`-prefixed; grouped settings use nested prefixes.

| Group | Prefix | Key fields |
|-------|--------|-----------|
| Root | `S4F_` | `app_name`, `app_version`, `environment`, `api_version`, `log_*` |
| Server | `S4F_SERVER_` | `host`, `port`, `root_path`, `max_request_body_bytes`, `gzip_min_size_bytes` |
| Security | `S4F_SECURITY_` | `cors_allow_origins`, `trusted_hosts`, `enable_hsts`, `rate_limit_enabled*`, `csrf_protection_enabled*` |
| Observability | `S4F_OBS_` | `metrics_enabled`, `tracing_enabled`, `service_name` |
| Database | `S4F_DB_` | pooling, statement timeout, replica host, `embedding_dimension` |
| Feature flags | `S4F_FLAG_` | all default OFF (HLD §19) |

`*` = placeholder, not enforced in Phase 2.3.

## Rules
- **Fail-fast**: invalid/missing config aborts startup (`get_settings()` raises).
- **Secrets never here** — `S4F_DB_PASSWORD` and future keys are vault-injected (SIDA §5).
- **Loaded once, injected** — nothing reads env ad hoc (LLD §9.1). See `server/.env.example`.
