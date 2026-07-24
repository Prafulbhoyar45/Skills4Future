#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
# scripts/bootstrap.sh — One-command developer setup (macOS/Linux). SIDA §15.
# Idempotent; safe to re-run.
# ─────────────────────────────────────────────────────────────
set -euo pipefail

echo "== Skills4Future AI Chat Agent :: Phase 2.1 bootstrap =="
cd "$(dirname "$0")/.."

require() {
  command -v "$1" >/dev/null 2>&1 || { echo "ERROR: '$1' not found. $2"; exit 1; }
  echo "  ✔ $1 found"
}

echo ""
echo "[1/5] Checking prerequisites..."
require python3 "Install Python 3.12 (see .python-version)."
require node    "Install Node 20 LTS (see .nvmrc)."
require npm     "Install Node 20 LTS (bundles npm)."
require docker  "Install Docker."

echo ""
echo "[2/5] Creating Python venv and installing server[dev]..."
[ -d .venv ] || python3 -m venv .venv
./.venv/bin/pip install --upgrade pip >/dev/null
./.venv/bin/pip install -e "server/.[dev]"

echo ""
echo "[3/5] Installing client dependencies..."
( cd client && npm ci )

echo ""
echo "[4/5] Installing git hooks..."
./.venv/bin/python -m pre_commit install
./.venv/bin/python -m pre_commit install --hook-type commit-msg

echo ""
echo "[5/5] Preparing local env files..."
[ -f server/.env ]       || cp server/.env.example server/.env
[ -f client/.env.local ] || cp client/.env.example client/.env.local

echo ""
echo "✔ Bootstrap complete."
echo "Next:"
echo "  docker compose up -d db cache   # start datastores"
echo "  make check                      # run all quality gates"
