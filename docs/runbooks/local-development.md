# Runbook: Local Development Platform

- **Trigger:** Developer needs to start/stop the local platform.
- **Severity:** N/A (developer procedure)
- **Owner:** Platform Engineering
- **Related:** SIDA §3, §15; `docker-compose.yml`; Environment Guide.

## Pre-checks
- [ ] Docker Desktop running.
- [ ] `make setup` (or `scripts/bootstrap.*`) completed at least once.

## Steps — start
1. `docker compose up -d db cache` — starts Postgres/pgvector (:5432) and Redis (:6379).
2. Confirm health: `docker compose ps` (both should be `healthy`).
3. Run quality gates: `make check`.

## Steps — stop
1. `docker compose down` (add `-v` to also drop the `db_data` volume — destroys local data).

## Verification
- [ ] `docker compose ps` shows `db` and `cache` healthy.
- [ ] `make check` passes.

## Rollback
- Reset local data: `docker compose down -v && docker compose up -d db cache`.

## Escalation
- Platform Engineering channel _(to be provisioned [TBC])_.
