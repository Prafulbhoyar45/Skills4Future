#!/usr/bin/env bash
# ============================================================================
# backup.sh — on-demand logical backup of PostgreSQL (schema + data + pgvector).
# Complements the scheduled `backup` container (ops/backup_loop.sh). Idempotent;
# each run writes a new timestamped dump into the `backups` volume AND (optionally)
# a host path. Verifies the dump is non-empty before reporting success.
#
# Usage:
#   ./deploy/backup.sh                 # dump into the backups docker volume
#   HOST_COPY=/opt/s4f/backups ./deploy/backup.sh   # also copy the dump to a host dir
# ============================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$ROOT"
COMPOSE="docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml"

log() { printf '\033[1;32m[backup]\033[0m %s\n' "$*"; }
die() { printf '\033[1;31m[backup][FATAL]\033[0m %s\n' "$*" >&2; exit 1; }

# Timestamp (UTC) — passed in, since the container clock is UTC.
TS="$(date -u +%Y%m%d-%H%M%S)"
FILE="s4f-manual-${TS}.dump"

# Read DB creds from the env the db container uses (compose defaults).
PGUSER="$(grep -E '^POSTGRES_USER=' .env 2>/dev/null | cut -d= -f2- || true)"; PGUSER="${PGUSER:-s4f}"
PGDB="$(grep -E '^POSTGRES_DB=' .env 2>/dev/null | cut -d= -f2- || true)"; PGDB="${PGDB:-skills4future}"

log "Backing up database '${PGDB}' as user '${PGUSER}' -> volume:/backups/${FILE}"
# Run pg_dump from inside the db container in custom format (compressed, restorable with pg_restore).
$COMPOSE exec -T db sh -c "pg_dump -U '${PGUSER}' -d '${PGDB}' -Fc" > "/tmp/${FILE}" \
  || die "pg_dump failed"

# verify non-empty
sz="$(wc -c < "/tmp/${FILE}")"
[ "$sz" -gt 1000 ] || die "dump looks too small (${sz} bytes) — aborting"
log "Dump created (${sz} bytes)."

# store into the backups volume (via the backup container which mounts it)
docker cp "/tmp/${FILE}" skills4future-backup-1:/backups/"${FILE}" \
  && log "Stored in backups volume: /backups/${FILE}" \
  || die "could not copy dump into the backups volume"

# optional host copy
if [ -n "${HOST_COPY:-}" ]; then
  mkdir -p "$HOST_COPY"
  cp "/tmp/${FILE}" "${HOST_COPY}/${FILE}"
  log "Copied to host: ${HOST_COPY}/${FILE}"
fi

rm -f "/tmp/${FILE}"
log "✅ Backup complete: ${FILE}"
