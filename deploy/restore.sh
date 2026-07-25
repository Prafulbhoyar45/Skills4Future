#!/usr/bin/env bash
# ============================================================================
# restore.sh — restore PostgreSQL from a pg_dump custom-format file.
# DESTRUCTIVE: overwrites the current database. Requires an explicit --yes.
# Idempotent in effect (restoring the same dump yields the same state).
#
# Usage:
#   ./deploy/restore.sh --list                       # list dumps in the backups volume
#   ./deploy/restore.sh --yes /backups/s4f-...dump   # restore from a volume path
#   ./deploy/restore.sh --yes /host/path/file.dump   # restore from a host file
# ============================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$ROOT"
COMPOSE="docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml"

log() { printf '\033[1;32m[restore]\033[0m %s\n' "$*"; }
die() { printf '\033[1;31m[restore][FATAL]\033[0m %s\n' "$*" >&2; exit 1; }

PGUSER="$(grep -E '^POSTGRES_USER=' .env 2>/dev/null | cut -d= -f2- || true)"; PGUSER="${PGUSER:-s4f}"
PGDB="$(grep -E '^POSTGRES_DB=' .env 2>/dev/null | cut -d= -f2- || true)"; PGDB="${PGDB:-skills4future}"

if [ "${1:-}" = "--list" ]; then
  log "Dumps in the backups volume:"
  docker exec skills4future-backup-1 sh -c 'ls -lh /backups 2>/dev/null || echo "(empty)"'
  exit 0
fi

[ "${1:-}" = "--yes" ] || die "refusing to restore without --yes. Usage: ./deploy/restore.sh --yes <dump-path>"
SRC="${2:-}"; [ -n "$SRC" ] || die "no dump path given"

# Make the dump available inside the db container at /tmp/restore.dump
if [ -f "$SRC" ]; then
  log "Using host dump: $SRC"
  docker cp "$SRC" skills4future-db-1:/tmp/restore.dump
else
  log "Using volume dump: $SRC (copying from backups volume)…"
  docker exec skills4future-backup-1 sh -c "cat '$SRC'" > /tmp/_restore.dump || die "dump not found in backups volume: $SRC"
  docker cp /tmp/_restore.dump skills4future-db-1:/tmp/restore.dump
  rm -f /tmp/_restore.dump
fi

log "⚠️  Restoring into database '${PGDB}' — this OVERWRITES current data."
# --clean --if-exists drops existing objects first; pgvector extension is recreated by the dump.
$COMPOSE exec -T db sh -c "pg_restore -U '${PGUSER}' -d '${PGDB}' --clean --if-exists --no-owner /tmp/restore.dump" \
  || die "pg_restore reported errors (review output above)"

$COMPOSE exec -T db sh -c "rm -f /tmp/restore.dump" || true
log "Restore finished. Verifying server can read the DB…"
"$ROOT/deploy/health-check.sh" || die "post-restore health check failed"
log "✅ Restore complete and verified."
