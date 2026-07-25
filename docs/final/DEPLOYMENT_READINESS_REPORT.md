# Deployment Readiness Report — 2026-07-25

Executed deployment verification (Part 12) + the restart-policy fix applied this audit.

## Health probes (executed)
| Probe | Result |
|---|---|
| `GET /api/v1/health` | ✅ 200 |
| `GET /api/v1/health/live` | ✅ 200 (liveness) |
| `GET /api/v1/health/ready` | ✅ 200 (readiness) |

## Containers (executed `docker inspect`)
| Container | Health | Running |
|---|---|---|
| skills4future-server-1 | healthy | ✅ |
| skills4future-db-1 | healthy | ✅ |
| skills4future-cache-1 | healthy | ✅ |
| skills4future-ollama-1 | healthy | ✅ |
| skills4future-client-1 | (no healthcheck) | ✅ |

## Restart policy — FINDING FIXED
**Finding:** the running long-running services showed `restart=no`, and `docker-compose.yml` declared
`restart: unless-stopped` **only on `backup`** — `db`, `cache`, `ollama`, `server`, `client` had no policy
(default `no`). On a crash or host reboot they would not auto-recover.

**Fix:** added `restart: unless-stopped` to `db`, `cache`, `ollama`, `server`, `client`. One-shot jobs
(`ollama-init`, `migrate`, `kb-bootstrap`) correctly keep `restart: "no"`. `docker compose config`
validates. **This applies on the next `docker compose --profile app up -d`** (which recreates the
containers with the policy); the currently-running instance keeps `restart=no` until then.

## Compose structure (verified)
- Profiles: `app` (server/client/migrate/backup), `bootstrap` (kb-bootstrap), `backup`.
- Startup ordering enforced: `server` depends on `db`/`cache`/`ollama` healthy **and** `migrate`
  completed-successfully (no schema → no backend). `ollama` health gates on the embedding model being
  pulled (can't start backend against an Ollama that can't embed).
- Healthchecks on `db`, `cache`, `ollama`.
- Backups: scheduled `pg_dump` with retention into a named volume (`backup` service, `unless-stopped`).
- Config is externalized via `${VAR}` with sane local defaults; secrets via `server/.env` (git-ignored).

## Deployment observations (honest, for production hardening)
- Compose targets `development` build stage for `server` and `client`; for a hardened production image,
  build production targets. (Out of scope for this audit — flagged, not changed.)
- `client` has no healthcheck — consider adding one for orchestration parity.
- Add CSP + HSTS and rate limiting at the production ingress (see `SECURITY_RELEASE_REPORT.md`).

## Verdict
Deployment verified: probes green, containers healthy, startup ordering + migration gate + backups sound.
The one concrete gap (missing restart policy) was **found and fixed**; apply it via a recreate on deploy.
