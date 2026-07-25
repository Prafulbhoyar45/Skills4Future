#!/usr/bin/env bash
# ============================================================================
# production-deploy.sh — deploy the Skills4Future BACKEND stack on the Oracle
# Cloud Always-Free ARM VM (Ubuntu 24.04). Frontend is on Netlify (not here).
#
# Idempotent: safe to re-run. Builds the production images, runs DB migrations,
# (optionally) bootstraps the knowledge base, brings up the backend, and verifies
# health. Exits non-zero on any failure.
#
# Usage:
#   ./deploy/production-deploy.sh            # deploy / update (no KB rebuild)
#   ./deploy/production-deploy.sh --bootstrap  # also (re)build the KB (first deploy)
# ============================================================================
set -euo pipefail

# ---- resolve repo root (script lives in ./deploy) ----
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

COMPOSE="docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml"
BACKEND_SERVICES="db cache ollama ollama-init migrate server backup"
BOOTSTRAP=0
[ "${1:-}" = "--bootstrap" ] && BOOTSTRAP=1

log()  { printf '\033[1;32m[deploy]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[deploy]\033[0m %s\n' "$*"; }
die()  { printf '\033[1;31m[deploy][FATAL]\033[0m %s\n' "$*" >&2; exit 1; }

# ---- Phase 0: preflight ----------------------------------------------------
log "Preflight checks…"
command -v docker >/dev/null 2>&1 || die "docker not installed"
docker compose version >/dev/null 2>&1 || die "docker compose v2 plugin not installed"
docker info >/dev/null 2>&1 || die "docker daemon not reachable (is the service running / are you in the docker group?)"
[ -f server/.env ] || die "server/.env is missing. Copy deploy/.env.production.example -> server/.env and fill secrets."

# required secrets must be present and not placeholders
for key in S4F_DB_PASSWORD S4F_SECURITY_JWT_SECRET GROK_API_KEY; do
  val="$(grep -E "^${key}=" server/.env | head -1 | cut -d= -f2-)"
  [ -n "$val" ] || die "server/.env is missing a value for ${key}"
  case "$val" in *change*|*CHANGE*|*placeholder*|*your-*|"") die "server/.env ${key} still looks like a placeholder — set a real value";; esac
done
log "Preflight OK."

# ---- Phase 1: build production images --------------------------------------
log "Building production images (ARM/amd64 native)…"
$COMPOSE --profile app build server

# ---- Phase 2: bring up datastores + pull embedding model -------------------
log "Starting datastores + pulling the bge-m3 embedding model (first run can take minutes)…"
$COMPOSE --profile app up -d db cache ollama ollama-init

# wait for ollama to report healthy (model pulled)
log "Waiting for Ollama (bge-m3) to become healthy…"
for i in $(seq 1 90); do
  s="$(docker inspect skills4future-ollama-1 --format '{{if .State.Health}}{{.State.Health.Status}}{{end}}' 2>/dev/null || true)"
  [ "$s" = "healthy" ] && { log "Ollama healthy."; break; }
  [ "$i" = "90" ] && die "Ollama did not become healthy (model pull may have failed). Check: docker logs skills4future-ollama-init-1"
  sleep 5
done

# ---- Phase 3: migrations (gate) --------------------------------------------
log "Applying database migrations…"
$COMPOSE --profile app run --rm migrate

# ---- Phase 4: optional KB bootstrap ----------------------------------------
if [ "$BOOTSTRAP" = "1" ]; then
  log "Bootstrapping the knowledge base (embedding committed sources)…"
  $COMPOSE --profile bootstrap run --rm kb-bootstrap
else
  warn "Skipping KB bootstrap (pass --bootstrap on first deploy or after a KB change)."
fi

# ---- Phase 5: start the backend --------------------------------------------
log "Starting the backend (server + scheduled backups)…"
$COMPOSE --profile app up -d $BACKEND_SERVICES

# ---- Phase 6: verify -------------------------------------------------------
log "Waiting for the API server to become healthy…"
for i in $(seq 1 40); do
  s="$(docker inspect skills4future-server-1 --format '{{if .State.Health}}{{.State.Health.Status}}{{end}}' 2>/dev/null || true)"
  [ "$s" = "healthy" ] && { log "Server healthy."; break; }
  [ "$i" = "40" ] && die "Server did not become healthy. Check: docker logs skills4future-server-1"
  sleep 5
done

log "Running health-check.sh…"
"$ROOT/deploy/health-check.sh" || die "post-deploy health check failed"

log "✅ Deployment complete. Backend is up. Point Netlify NEXT_PUBLIC_API_BASE_URL at https://<your-domain>/api/v1"
