# Environment Guide

How to prepare a local development environment (SIDA §15).

## Prerequisites

| Tool | Version | Why | Pin file |
|------|---------|-----|----------|
| Git | latest | Version control | — |
| Python | **3.12.x** | Backend runtime | `.python-version` |
| Node.js | **20 LTS** | Frontend runtime | `.nvmrc` |
| npm | 10.x (bundled) | Client package manager | `package.json` engines |
| Docker Desktop | latest | Local datastores (Postgres/pgvector, Redis) | — |
| make | optional | Command shortcuts | — |

> On Windows (primary platform), use **PowerShell** for `bootstrap.ps1` and Git Bash
> (or `make` via scoop/choco) for `make` targets.

## One-command setup

**Windows (PowerShell):**
```powershell
./scripts/bootstrap.ps1
```

**macOS / Linux:**
```bash
./scripts/bootstrap.sh
```

This creates the Python venv, installs `server[dev]` and client deps, installs git
hooks, and seeds local `.env` files from the committed `*.example` templates.

## Start the platform

```bash
docker compose up -d db cache     # Postgres+pgvector on :5432, Redis on :6379
# (app services come online in later phases; see docker-compose.yml "app" profile)
```

## Verify everything works

```bash
make check        # server: ruff+mypy+pytest ; client: eslint+prettier+tsc+vitest
```

All green → your environment is ready and you can start Phase 2.2 work.

## Environment variables

- Server: `S4F_`-prefixed vars; see [`server/.env.example`](../server/.env.example).
- Client: `NEXT_PUBLIC_`-prefixed public vars; see [`client/.env.example`](../client/.env.example).
- **Never** put real secrets in `.env` files. See [Secrets Management](secrets-management.md).

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `python` not 3.12 | Install/select 3.12 (see `.python-version`) |
| `npm ci` fails | Ensure Node 20 (`nvm use`), delete `node_modules`, retry |
| Port 5432/6379 in use | Stop conflicting local Postgres/Redis or change compose ports |
| pre-commit not running | `make hooks` (installs pre-commit + commit-msg hooks) |
