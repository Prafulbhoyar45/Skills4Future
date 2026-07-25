#!/usr/bin/env bash
# ============================================================================
# health-check.sh — verify the running backend is healthy end to end.
# Idempotent, read-only. Exit 0 = all green, non-zero = a check failed.
#
# Usage: ./deploy/health-check.sh   (optionally: API=http://host:8000 ./deploy/health-check.sh)
# ============================================================================
set -euo pipefail
API="${API:-http://localhost:8000}"
FAIL=0
# python3 on the Ubuntu target; fall back to python for portability.
PY="$(command -v python3 || command -v python || true)"

ok()   { printf '  \033[1;32m✓\033[0m %s\n' "$*"; }
bad()  { printf '  \033[1;31m✗\033[0m %s\n' "$*"; FAIL=1; }

echo "Health check against ${API}"

# --- container states ---
for c in db cache ollama server; do
  name="skills4future-${c}-1"
  st="$(docker inspect "$name" --format '{{.State.Status}}/{{if .State.Health}}{{.State.Health.Status}}{{else}}n/a{{end}}' 2>/dev/null || echo 'missing')"
  case "$st" in
    running/healthy|running/n/a) ok "container $c: $st" ;;
    *) bad "container $c: $st" ;;
  esac
done

# --- HTTP probes ---
for p in health health/live health/ready; do
  code="$(curl -s -m 8 -o /dev/null -w '%{http_code}' "${API}/api/v1/${p}" || echo 000)"
  [ "$code" = "200" ] && ok "GET /api/v1/${p} -> 200" || bad "GET /api/v1/${p} -> ${code}"
done

# --- deep readiness (db + vector store + embedding provider) via analytics/health if creds provided ---
if [ -n "${ADMIN_EMAIL:-}" ] && [ -n "${ADMIN_PASSWORD:-}" ] && [ -n "$PY" ]; then
  TOKEN="$(curl -s -m 15 -X POST "${API}/api/v1/auth/login" -H 'Content-Type: application/json' \
    -d "{\"email\":\"${ADMIN_EMAIL}\",\"password\":\"${ADMIN_PASSWORD}\"}" \
    | "$PY" -c 'import sys,json;print(json.load(sys.stdin).get("access_token",""))' 2>/dev/null || true)"
  if [ -n "$TOKEN" ]; then
    ok "auth: admin login succeeded"
    curl -s -m 15 "${API}/api/v1/analytics/health" -H "Authorization: Bearer $TOKEN" \
      | "$PY" -c 'import sys,json;d=json.load(sys.stdin);
db=d.get("database",{}).get("status"); vs=d.get("vector_store",{}); emb=d.get("embedding_provider",{});
print("  db=%s vectors=%s embed=%s/%s"%(db, vs.get("vectors"), emb.get("provider"), emb.get("model")));
sys.exit(0 if db=="ok" and emb.get("status")=="ok" else 1)' \
      && ok "deep health: db + embedding provider OK" || bad "deep health check failed"
  else
    bad "auth: admin login failed"
  fi
else
  echo "  (set ADMIN_EMAIL/ADMIN_PASSWORD [+python] to also run the deep DB+embedding check)"
fi

# --- disk headroom (backups + volumes live on this disk). Linux df -P; skip if non-numeric. ---
usep="$(df -P / 2>/dev/null | awk 'NR==2{gsub(/%/,"",$5); print $5}')"
case "${usep:-}" in
  ''|*[!0-9]*) echo "  (disk usage check skipped — non-Linux df output)";;
  *) if [ "$usep" -gt 100 ]; then echo "  (disk usage check skipped — implausible value from non-Linux df)";
     elif [ "$usep" -lt 90 ]; then ok "root disk ${usep}% used";
     else bad "root disk ${usep}% used (>90% — prune images/logs/old backups)"; fi;;
esac

echo
[ "$FAIL" = "0" ] && { echo "ALL HEALTHY"; exit 0; } || { echo "HEALTH CHECK FAILED"; exit 1; }
