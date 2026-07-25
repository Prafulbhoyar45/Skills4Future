# Operations Runbook — Skills4Future Backend

Day-2 operations for the Oracle ARM VM. All commands run from the repo root on the VM.
`C="docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml"`

## Workflows

### Startup (after reboot)
Containers have `restart: unless-stopped`, so they auto-start on boot. If not:
```bash
$C --profile app up -d db cache ollama ollama-init migrate server backup
./deploy/health-check.sh
```

### Shutdown (maintenance)
```bash
./deploy/backup.sh                 # take a backup first
$C --profile app stop server       # stop serving (keep data services)
# ... maintenance ...
$C --profile app up -d server
```
Full stop: `$C --profile app down` (keeps named volumes → data safe). **Never** add `-v` (deletes data).

### Deploy / update
```bash
./deploy/update.sh                 # backup → pull → build → migrate → recreate server → verify
```

### Upgrade a base image (e.g., ollama/postgres)
```bash
./deploy/backup.sh
$C --profile app pull db cache ollama
$C --profile app up -d db cache ollama ollama-init
$C --profile app up -d --force-recreate --no-deps server
./deploy/health-check.sh
```
> Postgres MAJOR version upgrades need a dump/restore (pgvector re-created by the dump). Same major
> (pg16.x → pg16.y) is a straight image pull.

### Backup workflow
- **Automatic:** the `backup` container runs `ops/backup_loop.sh` — scheduled `pg_dump` into the `backups`
  volume with retention (`BACKUP_INTERVAL_SECONDS`, `BACKUP_RETENTION_DAYS`).
- **On-demand:** `./deploy/backup.sh` (optionally `HOST_COPY=/opt/s4f/backups ./deploy/backup.sh`).
- **Off-site:** periodically copy dumps off the VM (see `BACKUP_RECOVERY.md`).

### Restore workflow
```bash
./deploy/restore.sh --list
./deploy/restore.sh --yes /backups/<dump>       # DESTRUCTIVE — overwrites current DB
```

### Disaster recovery (VM lost)
1. Recreate the VM (`ORACLE_SETUP.md`), install Docker.
2. `git clone`, restore `server/.env` from your secret store.
3. `./deploy/production-deploy.sh` (starts stack; KB rebuildable via `--bootstrap`).
4. `./deploy/restore.sh --yes <off-site dump>` to recover conversation/analytics data.
5. Re-point DNS if the IP changed; verify with `health-check.sh`.
RPO = last backup age; RTO ≈ 20–40 min (mostly bge-m3 pull + restore).

## Routine tasks
| Task | Command |
|---|---|
| Tail server logs | `$C logs -f --tail=200 server` |
| All container status | `docker ps --format '{{.Names}}\t{{.Status}}'` |
| Health snapshot | `./deploy/health-check.sh` |
| Restart just the server | `$C --profile app up -d --force-recreate --no-deps server` |
| Rotate a secret | edit `server/.env` → `$C --profile app up -d --force-recreate --no-deps server` |
| Prune disk | `docker image prune -f && docker builder prune -f` |
| DB shell | `$C exec db psql -U s4f -d skills4future` |
| Vector count | `$C exec db psql -U s4f -d skills4future -c "select count(*) from chunks;"` |
| Re-seed users | `$C --profile app run --rm --entrypoint python migrate scripts/init_seed.py` |

## Known operational note — generation quota
Generation is on the **Groq free tier** (per-model daily cap). Under sustained load some requests return
`provider_unavailable`; the system **abstains, never fabricates**, and the circuit breaker isolates the
capped model and fails over along the chain. For steady traffic, provision a **paid Groq tier** (no code
change — same `GROK_API_KEY`/chain). Embeddings are self-hosted (no external quota).
