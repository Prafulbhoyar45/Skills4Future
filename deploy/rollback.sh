#!/usr/bin/env bash
# ============================================================================
# rollback.sh — roll the backend back to the previous working state.
# Two modes:
#   (a) code/image rollback: check out the previous git ref and redeploy;
#   (b) data rollback: restore the most recent (or a named) DB backup.
# Idempotent; verifies health afterwards. Requires --yes for data restore.
#
# Usage:
#   ./deploy/rollback.sh --code <git-ref>       # redeploy a previous commit/tag
#   ./deploy/rollback.sh --data --yes           # restore the newest DB backup
#   ./deploy/rollback.sh --data --yes <dump>    # restore a specific dump
# ============================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$ROOT"

log() { printf '\033[1;32m[rollback]\033[0m %s\n' "$*"; }
die() { printf '\033[1;31m[rollback][FATAL]\033[0m %s\n' "$*" >&2; exit 1; }

MODE="${1:-}"
case "$MODE" in
  --code)
    REF="${2:-}"; [ -n "$REF" ] || die "give a git ref: ./deploy/rollback.sh --code <ref>"
    [ -d .git ] || die "not a git checkout — cannot code-rollback"
    log "Checking out ${REF}…"
    git fetch --all --tags --quiet || true
    git checkout "$REF" || die "git checkout ${REF} failed"
    log "Redeploying at ${REF}…"
    "$ROOT/deploy/production-deploy.sh"      # rebuilds + verifies
    ;;
  --data)
    [ "${2:-}" = "--yes" ] || die "refusing data rollback without --yes"
    DUMP="${3:-}"
    if [ -z "$DUMP" ]; then
      log "Selecting the newest dump in the backups volume…"
      DUMP="$(docker exec skills4future-backup-1 sh -c 'ls -1t /backups/*.dump 2>/dev/null | head -1' || true)"
      [ -n "$DUMP" ] || die "no dumps found in the backups volume"
      log "Newest dump: ${DUMP}"
    fi
    "$ROOT/deploy/restore.sh" --yes "$DUMP"
    ;;
  *)
    die "usage: ./deploy/rollback.sh --code <ref> | --data --yes [dump]"
    ;;
esac

log "Verifying health after rollback…"
"$ROOT/deploy/health-check.sh" || die "post-rollback health check failed"
log "✅ Rollback complete and verified."
