#!/usr/bin/env bash
# ============================================================================
# update.sh — pull the latest code + images and roll the backend forward safely.
# Idempotent. Takes a DB backup first, then rebuilds and recreates the server
# with zero-downtime-ish recreate (compose keeps deps up). Verifies health and
# auto-suggests rollback on failure.
#
# Usage: ./deploy/update.sh   (run from the VM, on the deployment branch)
# ============================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$ROOT"
COMPOSE="docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml"

log() { printf '\033[1;32m[update]\033[0m %s\n' "$*"; }
warn(){ printf '\033[1;33m[update]\033[0m %s\n' "$*"; }
die() { printf '\033[1;31m[update][FATAL]\033[0m %s\n' "$*" >&2; exit 1; }

# 1) safety backup
log "Taking a safety backup before updating…"
"$ROOT/deploy/backup.sh" || die "pre-update backup failed — aborting update"

# 2) record current image id (for rollback reference)
PREV_IMAGE="$(docker inspect skills4future-server-1 --format '{{.Image}}' 2>/dev/null || echo none)"
log "Current server image: ${PREV_IMAGE}"

# 3) pull latest code (if this is a git checkout)
if [ -d .git ]; then
  log "Pulling latest code…"
  git pull --ff-only || warn "git pull skipped/failed (detached or dirty tree) — continuing with local code"
fi

# 4) rebuild + apply migrations + recreate server
log "Rebuilding images…"
$COMPOSE --profile app build server
log "Applying migrations…"
$COMPOSE --profile app run --rm migrate
log "Recreating the server…"
$COMPOSE --profile app up -d --force-recreate --no-deps server

# 5) verify
log "Verifying health…"
for i in $(seq 1 40); do
  s="$(docker inspect skills4future-server-1 --format '{{if .State.Health}}{{.State.Health.Status}}{{end}}' 2>/dev/null || true)"
  [ "$s" = "healthy" ] && break
  [ "$i" = "40" ] && { warn "server unhealthy after update"; warn "ROLL BACK with: ./deploy/rollback.sh"; die "update failed health check"; }
  sleep 5
done
"$ROOT/deploy/health-check.sh" || { warn "ROLL BACK with: ./deploy/rollback.sh"; die "post-update health check failed"; }

log "🧹 Pruning dangling images…"
docker image prune -f >/dev/null 2>&1 || true
log "✅ Update complete and verified."
