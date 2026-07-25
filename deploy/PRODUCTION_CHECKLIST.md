# Production Checklist — Skills4Future (Oracle + Netlify)

Tick every box before going live. Grouped by owner/stage.

## Infrastructure (Oracle)
- [ ] Always-Free Ampere A1 VM created (4 OCPU / 24 GB / ≤200 GB, Ubuntu 24.04 aarch64)
- [ ] SSH key-only login; `root` login disabled
- [ ] Oracle Security List ingress = **22 (your IP), 80, 443** only
- [ ] Host `ufw` enabled, same allow-list; active after reboot
- [ ] Docker Engine + Compose v2 installed (arm64); user in `docker` group
- [ ] `timedatectl` = UTC, NTP synced

## Secrets & config (`server/.env`)
- [ ] `S4F_DB_PASSWORD` set (strong) and matches root `.env` `POSTGRES_PASSWORD`
- [ ] `S4F_SECURITY_JWT_SECRET` set (64+ random)
- [ ] `GROK_API_KEY` set; `GROK_BASE_URL=https://api.groq.com/openai/v1`
- [ ] `S4F_AI_GENERATION_CHAIN` = the 3-model Groq chain
- [ ] `S4F_SECURITY_CORS_ALLOW_ORIGINS` includes the Netlify origin(s)
- [ ] Ollama embedding override kept (`bge-m3`, dim 1024) — **not** switched to gemini
- [ ] `server/.env` is git-ignored (verified) and stored in a secret manager
- [ ] `.env.example` / `deploy/.env.production.example` contain placeholders only

## Build & images (verified in this audit)
- [x] All images multi-arch / arm64 (pgvector, redis, ollama, python:3.12-slim)
- [x] Server runs **`target: production`** (uvicorn, no `--reload`) — `deploy/docker-compose.prod.yml`
- [x] Production image includes **httpx** (runtime AI HTTP client) and **ingestion-pdf** (PDF/DOCX/PPTX)
- [x] Containers run **non-root** (`appuser` uid 10001)
- [x] No docker socket mount, no `privileged`, no extra capabilities
- [x] Bounded json-file logging (10m × 3–5) — no disk-fill risk
- [x] `restart: unless-stopped` on db/cache/ollama/server/backup; one-shots `"no"`

## Deploy
- [ ] `./deploy/production-deploy.sh --bootstrap` completed (KB embedded)
- [ ] Users seeded (`init_seed.py`); default passwords rotated for production
- [ ] `./deploy/health-check.sh` all green (containers + `/health,/live,/ready` + deep DB/embedding)
- [ ] `curl https://api.<domain>/api/v1/health` → 200 through Caddy TLS

## TLS / DNS / edge
- [ ] DNS `A` record `api.<domain>` → VM IP
- [ ] Caddy serving valid Let's Encrypt cert on 443; HTTP→HTTPS redirect
- [ ] Security headers present (nosniff, frame DENY, referrer-policy) — from `next.config`/API middleware
- [ ] (Recommended) add HSTS + CSP at Caddy for the API edge

## Frontend (Netlify)
- [ ] Netlify site builds `client/` (repo `netlify.toml`, base `client`, Node 20)
- [ ] `NEXT_PUBLIC_API_BASE_URL=https://api.<domain>/api/v1`, `NEXT_PUBLIC_ENVIRONMENT=production`
- [ ] Redeployed after env change; login + one grounded chat verified from the browser

## Backups / DR
- [ ] `backup` container running; `BACKUP_INTERVAL_SECONDS` / `RETENTION_DAYS` set
- [ ] Off-site copy configured (scp/rclone/object storage cron)
- [ ] Restore tested at least once (`restore.sh` into a throwaway DB) — see `BACKUP_RECOVERY.md`

## Monitoring
- [ ] External uptime monitor on `/health/live`
- [ ] On-VM `health-check.sh` cron (optional) with alerting
- [ ] Know where logs are (`docker compose … logs server`) and how to read `correlation_id`

## Known accepted conditions (not blockers)
- [ ] Groq **free-tier** generation quota accepted (abstains, never fabricates); upgrade to paid Groq for
      steady traffic (no code change)
- [ ] Single-node (no HA) accepted for the Always-Free tier
- [ ] Uploaded documents are ephemeral by design (TTL) — not persisted, nothing to back up
