#!/usr/bin/env bash
# D-5 · Restore with automatic verification.
#
# Every restore verifies table count, active KB version, embedding spaces and vector
# counts. A restore that "ran without an error" is not evidence — during Deployment
# Qualification a `docker cp`-based restore reported one error, produced ZERO tables, and
# could easily have been mistaken for a corrupt backup.
#
# Streams the archive over stdin: `docker cp` container paths are rewritten by MSYS/Git
# Bash on Windows hosts, which silently breaks the restore.
#
# Usage:
#   ops/restore.sh <backup.dump> [db_container]
#   ops/restore.sh latest                      # newest archive in the backups volume

set -euo pipefail

BACKUP="${1:-latest}"
DB_CONTAINER="${2:-skills4future-db-1}"
PGUSER="${POSTGRES_USER:-s4f}"
PGDATABASE="${POSTGRES_DB:-skills4future}"

echo "── restore ───────────────────────────────────────────────────────"

if [ "$BACKUP" = "latest" ]; then
  # Resolve AND stream the newest archive entirely inside one container invocation. The
  # container-internal path (/backups/...) must never be interpolated into a host-shell
  # command word: on a Windows/MSYS host it is rewritten to a Windows path, and the restore
  # then fails with "can't open C:/Program Files/Git/backups/...". Keeping it inside the
  # container's own sh makes the tool portable across host shells.
  NAME=$(docker run --rm -v skills4future_backups:/backups alpine \
    sh -c 'ls -1t /backups/s4f_*.dump 2>/dev/null | head -1 | sed "s#.*/##"')
  [ -n "$NAME" ] || { echo "no backup found in the backups volume"; exit 1; }
  echo "source          : ${NAME} (from backups volume)"
  STREAM="docker run --rm -i -v skills4future_backups:/backups alpine sh -c 'cat /backups/${NAME}'"
else
  [ -f "$BACKUP" ] || { echo "no such file: $BACKUP"; exit 1; }
  echo "source          : ${BACKUP} ($(wc -c < "$BACKUP") bytes)"
  STREAM="cat ${BACKUP}"
fi

# 0. Land the archive inside the db container ONCE. Verifying and restoring from an
#    in-container file avoids two host-shell hazards: (a) MSYS path translation of a
#    container path, and (b) a streamed integrity check where pg_restore -l reads the TOC
#    and closes the pipe early, giving `cat` a SIGPIPE that `pipefail` turns into a spurious
#    failure. One landing, then two reads of a real file.
IN_DB="/tmp/s4f_restore.dump"
echo "── staging archive into ${DB_CONTAINER} ─────────────────────────"
eval "$STREAM" | docker exec -i "$DB_CONTAINER" sh -c "cat > ${IN_DB}"
docker exec "$DB_CONTAINER" sh -c "wc -c < ${IN_DB}" | sed 's/^/  staged bytes: /'

# 1. Integrity BEFORE touching the database — never destroy a working database for an
#    archive that turns out to be unreadable. In-container paths are wrapped in `sh -c` so
#    an MSYS host does not rewrite the /tmp path in the pg_restore argument.
echo "── integrity check ───────────────────────────────────────────────"
if ! docker exec "$DB_CONTAINER" sh -c "pg_restore -l ${IN_DB}" >/dev/null 2>&1; then
  echo "ABORT: archive is not a readable pg_dump archive"
  docker exec "$DB_CONTAINER" sh -c "rm -f ${IN_DB}"
  exit 1
fi
echo "  archive readable (pg_restore -l OK)"

# 2. Restore from the staged file.
echo "── restoring ─────────────────────────────────────────────────────"
set +e
docker exec "$DB_CONTAINER" sh -c \
  "pg_restore -U ${PGUSER} -d ${PGDATABASE} --no-owner --clean --if-exists ${IN_DB}" 2>/tmp/restore.err
set -e
docker exec "$DB_CONTAINER" sh -c "rm -f ${IN_DB}"
ERRORS=$(grep -ci "^pg_restore: error" /tmp/restore.err 2>/dev/null || echo 0)
echo "  pg_restore errors: ${ERRORS}"

# 3. VERIFY — the part that makes this a recovery procedure rather than a hope.
echo "── verification ──────────────────────────────────────────────────"
docker exec "$DB_CONTAINER" psql -U "$PGUSER" -d "$PGDATABASE" -t -A -F'|' -c "
WITH t AS (SELECT count(*) n FROM information_schema.tables WHERE table_schema='public'),
     v AS (SELECT count(*) n FROM kb_versions WHERE is_active),
     a AS (SELECT version_number, embedding_provider, embedding_model,
                  embedding_dimension, embedding_space_id
             FROM kb_versions WHERE is_active),
     e AS (SELECT count(*) FILTER (WHERE vector IS NOT NULL) v1536,
                  count(*) FILTER (WHERE vector_1024 IS NOT NULL) v1024,
                  count(*) FILTER (WHERE vector IS NOT NULL AND vector_1024 IS NOT NULL) dual
             FROM embeddings)
SELECT 'tables='||t.n, 'active_versions='||v.n,
       'active=v'||COALESCE(a.version_number::text,'-'),
       'space='||COALESCE(a.embedding_provider,'-')||':'||COALESCE(a.embedding_model,'-')
              ||'@'||COALESCE(a.embedding_dimension::text,'-')
              ||' ['||COALESCE(a.embedding_space_id,'-')||']',
       'vectors_1536='||e.v1536, 'vectors_1024='||e.v1024, 'dual_space='||e.dual
FROM t, v, e LEFT JOIN a ON true;" | tr '|' '\n' | sed 's/^/  /'

# 4. Assert the invariants a restore must satisfy.
FAIL=0
TABLES=$(docker exec "$DB_CONTAINER" psql -U "$PGUSER" -d "$PGDATABASE" -t -A -c \
  "SELECT count(*) FROM information_schema.tables WHERE table_schema='public';")
ACTIVE=$(docker exec "$DB_CONTAINER" psql -U "$PGUSER" -d "$PGDATABASE" -t -A -c \
  "SELECT count(*) FROM kb_versions WHERE is_active;")
DUAL=$(docker exec "$DB_CONTAINER" psql -U "$PGUSER" -d "$PGDATABASE" -t -A -c \
  "SELECT count(*) FROM embeddings WHERE vector IS NOT NULL AND vector_1024 IS NOT NULL;")

[ "$TABLES" -gt 0 ]  || { echo "  FAIL: 0 tables restored"; FAIL=1; }
[ "$ACTIVE" = "1" ]  || { echo "  FAIL: active KB versions = ${ACTIVE} (must be exactly 1)"; FAIL=1; }
[ "$DUAL" = "0" ]    || { echo "  FAIL: ${DUAL} rows occupy two embedding spaces"; FAIL=1; }
[ "$ERRORS" = "0" ]  || { echo "  WARN: pg_restore reported ${ERRORS} error(s)"; }

if [ "$FAIL" = "0" ]; then
  echo "  RESTORE VERIFIED"
else
  echo "  RESTORE VERIFICATION FAILED"
  exit 1
fi

echo
echo "Next: confirm runtime health —"
echo "  curl -s localhost:\${SERVER_PORT:-8000}/health/ready | jq '.status, .components[]'"
