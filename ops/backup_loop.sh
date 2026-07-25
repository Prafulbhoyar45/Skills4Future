#!/bin/sh
# D-5 · Scheduled backup loop.
#
# Runs pg_dump on an interval into the `backups` volume, validates the archive, and
# enforces retention. Recovery previously depended on an operator remembering to take a
# manual host-local dump — during Deployment Qualification that manual dump was the ONLY
# reason KB v4 survived a teardown.
#
# Interval and retention come from the environment (BACKUP_INTERVAL_SECONDS,
# BACKUP_RETENTION_DAYS) so the schedule is configuration, not code.

set -eu

DIR=/backups
INTERVAL="${BACKUP_INTERVAL_SECONDS:-86400}"
RETENTION="${BACKUP_RETENTION_DAYS:-14}"

mkdir -p "$DIR"
echo "backup loop: every ${INTERVAL}s, retaining ${RETENTION} days, into ${DIR}"

while true; do
  STAMP=$(date -u +%Y%m%dT%H%M%SZ)
  FILE="${DIR}/s4f_${STAMP}.dump"

  if pg_dump -Fc -f "$FILE" 2>/tmp/pgdump.err; then
    # Integrity validation: a dump that cannot be listed is not a backup. This catches
    # truncated or corrupt archives at creation time rather than during an incident.
    if pg_restore -l "$FILE" >/dev/null 2>&1; then
      SIZE=$(wc -c < "$FILE")
      echo "$(date -u +%FT%TZ) backup OK  ${FILE}  ${SIZE} bytes"
      # Record a manifest line so restore tooling and operators can see history.
      echo "${STAMP} ${FILE} ${SIZE}" >> "${DIR}/MANIFEST"
    else
      echo "$(date -u +%FT%TZ) BACKUP CORRUPT (pg_restore -l failed): ${FILE}" >&2
      rm -f "$FILE"
    fi
  else
    # Remove the partial file. A failed pg_dump still creates the target, and a
    # zero-byte archive sitting in the backup directory looks like a backup until the
    # day it is needed.
    rm -f "$FILE"
    echo "$(date -u +%FT%TZ) BACKUP FAILED: $(cat /tmp/pgdump.err)" >&2
  fi

  # Retention: delete archives older than RETENTION days. Never deletes the newest.
  NEWEST=$(ls -1t "${DIR}"/s4f_*.dump 2>/dev/null | head -1 || true)
  find "$DIR" -name 's4f_*.dump' -type f -mtime "+${RETENTION}" 2>/dev/null | while read -r old; do
    [ "$old" = "$NEWEST" ] && continue
    echo "$(date -u +%FT%TZ) retention: removing $old"
    rm -f "$old"
  done

  sleep "$INTERVAL"
done
