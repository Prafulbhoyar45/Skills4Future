# Backup & Recovery — Skills4Future

## What must be backed up
| Data | Where | Backup method | Rebuildable? |
|---|---|---|---|
| **PostgreSQL** (users, conversations, analytics, KB chunks + **pgvector** embeddings) | `db_data` volume | `pg_dump` (custom format) | Partly — KB re-embeddable via bootstrap; conversations/analytics are NOT |
| Ollama model (bge-m3) | `ollama_models` volume | none needed | ✅ re-pulled by `ollama-init` |
| KB source content | committed in the repo | git | ✅ |
| Uploaded documents (Ask-PDF) | in-memory, TTL 3600s | none — **ephemeral by design** | n/a |
| Secrets (`server/.env`) | the VM | **your secret store** (NOT in git) | ❌ must be kept safe |

**The only stateful thing to protect is PostgreSQL.** Everything else is rebuildable or ephemeral.

## Automatic backups
The `backup` container (`restart: unless-stopped`) runs `ops/backup_loop.sh`:
- `pg_dump` on an interval (`BACKUP_INTERVAL_SECONDS`, default 86400 = daily) into the `backups` volume.
- Retention `BACKUP_RETENTION_DAYS` (default 14) — older dumps pruned.
Tune these in root `.env` or `deploy/.env.production.example`.

## On-demand backup
```bash
./deploy/backup.sh                                  # into the backups volume
HOST_COPY=/opt/s4f/backups ./deploy/backup.sh       # + a copy on the host filesystem
```

## Off-site copy (recommended — protects against VM loss)
```bash
# copy the newest dump off the VM (run from your workstation)
scp ubuntu@<vm-ip>:/opt/s4f/backups/s4f-*.dump ./offsite/
# or push to Oracle Object Storage / S3 / rclone target on a cron
```
Automate with cron on the VM:
```bash
# /etc/cron.daily/s4f-offsite  (example, adjust to your storage)
HOST_COPY=/opt/s4f/backups /home/ubuntu/skills4future/deploy/backup.sh
rclone copy /opt/s4f/backups <remote>:s4f-backups --max-age 25h
```

## Restore
```bash
./deploy/restore.sh --list                    # see available dumps
./deploy/restore.sh --yes /backups/<dump>     # DESTRUCTIVE: overwrites the current DB
```
`restore.sh` uses `pg_restore --clean --if-exists`; the dump recreates the `vector` extension and the
`chunks` embeddings. It runs `health-check.sh` afterward to confirm the server reads the restored DB.

## Full disaster recovery (VM destroyed)
1. New VM + Docker (`ORACLE_SETUP.md`).
2. `git clone`; restore `server/.env` from your secret store.
3. `./deploy/production-deploy.sh` — brings the stack up (bge-m3 re-pulled automatically).
4. `./deploy/restore.sh --yes <off-site dump>` — recover users/conversations/analytics + embeddings.
   *(If you have no DB dump, run `./deploy/production-deploy.sh --bootstrap` to rebuild the KB from
   committed sources — you get a working assistant, minus historical conversations/analytics.)*
5. Re-point DNS; `./deploy/health-check.sh`.

**RPO** = age of the last off-site dump (≤ 24 h with daily backups). **RTO** ≈ 20–40 min.

## Verify a backup is restorable (do this quarterly)
Spin up a throwaway Postgres, `pg_restore` the dump, check row counts:
```bash
docker run -d --name s4f-verify -e POSTGRES_PASSWORD=x pgvector/pgvector:pg16
docker cp <dump> s4f-verify:/tmp/d.dump
docker exec s4f-verify sh -c 'createdb -U postgres t && pg_restore -U postgres -d t /tmp/d.dump && psql -U postgres -d t -c "select count(*) from chunks;"'
docker rm -f s4f-verify
```
