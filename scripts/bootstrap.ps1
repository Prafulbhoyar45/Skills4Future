# ─────────────────────────────────────────────────────────────
# scripts/bootstrap.ps1 — One-command developer setup for Windows (SIDA §15).
# Platform primary: win32 / PowerShell. Idempotent; safe to re-run.
# ─────────────────────────────────────────────────────────────
#Requires -Version 5.1
$ErrorActionPreference = "Stop"

Write-Host "== Skills4Future AI Chat Agent :: Phase 2.1 bootstrap ==" -ForegroundColor Cyan
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Assert-Command($name, $hint) {
  if (-not (Get-Command $name -ErrorAction SilentlyContinue)) {
    throw "Required tool '$name' not found. $hint"
  }
  Write-Host "  ✔ $name found" -ForegroundColor Green
}

Write-Host "`n[1/5] Checking prerequisites..." -ForegroundColor Yellow
Assert-Command python "Install Python 3.12 (see .python-version)."
Assert-Command node   "Install Node 20 LTS (see .nvmrc)."
Assert-Command npm    "Install Node 20 LTS (bundles npm)."
Assert-Command docker "Install Docker Desktop."

Write-Host "`n[2/5] Creating Python venv and installing server[dev]..." -ForegroundColor Yellow
if (-not (Test-Path ".venv")) { python -m venv .venv }
& .\.venv\Scripts\python.exe -m pip install --upgrade pip | Out-Null
& .\.venv\Scripts\python.exe -m pip install -e "server/.[dev]"

Write-Host "`n[3/5] Installing client dependencies..." -ForegroundColor Yellow
Push-Location client
npm ci
Pop-Location

Write-Host "`n[4/5] Installing git hooks (pre-commit + commit-msg)..." -ForegroundColor Yellow
& .\.venv\Scripts\python.exe -m pre_commit install
& .\.venv\Scripts\python.exe -m pre_commit install --hook-type commit-msg

Write-Host "`n[5/5] Preparing local env files..." -ForegroundColor Yellow
if (-not (Test-Path "server/.env"))       { Copy-Item "server/.env.example" "server/.env" }
if (-not (Test-Path "client/.env.local")) { Copy-Item "client/.env.example" "client/.env.local" }

Write-Host "`n✔ Bootstrap complete." -ForegroundColor Green
Write-Host "Next:" -ForegroundColor Cyan
Write-Host "  docker compose up -d db cache   # start datastores"
Write-Host "  make check                      # run all quality gates (or use VS Code task 'check (all)')"
