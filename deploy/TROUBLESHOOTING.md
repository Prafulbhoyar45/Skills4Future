# Troubleshooting — Skills4Future Backend

`C="docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml"`

## The server won't start / stays unhealthy
1. `docker logs skills4future-server-1 --tail=100`
2. **Waiting on Ollama?** The server `depends_on: ollama service_healthy`, and Ollama is healthy only after
   `ollama-init` pulls **bge-m3**. Check: `docker logs skills4future-ollama-init-1`. First pull is slow.
3. **Migration failed?** Server won't start unless `migrate` completed. Run `$C --profile app run --rm migrate`.
4. **Missing secret?** `production-deploy.sh` preflight blocks placeholders; verify `server/.env`.

## Chat returns `provider_unavailable`
- **Cause:** Groq free-tier per-model daily cap. Not a bug — the system abstains, never fabricates.
- **Check:** `analytics/health` → `llm_provider.circuit_breakers` (models `open` = capped).
- **Fix:** wait for cooldown, or provision a **paid Groq tier** (same key/chain, no code change).

## Chat abstains with `NO_CONTEXT` / no citations on a topic
- The KB may not cover it. Verify vectors exist: `$C exec db psql -U s4f -d skills4future -c "select count(*) from chunks;"` (expect ≈466).
- If 0, the KB wasn't bootstrapped: `$C --profile bootstrap run --rm kb-bootstrap`.

## Embeddings failing / retrieval empty
- Ollama reachable? `$C exec server python -c "import httpx;print(httpx.get('http://ollama:11434/api/tags').status_code)"` → 200.
- Model present? `docker exec skills4future-ollama-1 ollama list` → should list `bge-m3`.
- Dimension mismatch? Runtime must be `bge-m3`/**1024** (compose override). If someone set gemini/1536,
  vectors won't match → re-bootstrap after fixing the provider.

## Frontend can't reach the API (CORS / network)
- Browser console shows a CORS error → add the Netlify origin to `S4F_SECURITY_CORS_ALLOW_ORIGINS` in
  `server/.env`, then `$C --profile app up -d --force-recreate --no-deps server`.
- `NEXT_PUBLIC_API_BASE_URL` must be the **public** URL ending in `/api/v1` (build-time var — rebuild
  Netlify after changing it).
- TLS/proxy: `curl -I https://api.<domain>/api/v1/health`; check `sudo systemctl status caddy` and DNS.

## 401 on every request
- Token expired (1 h TTL) → re-login. Malformed/absent token → 401 by design.
- Clock skew on the VM (JWT `exp`): `sudo timedatectl` — ensure NTP sync, TZ UTC.

## Ask-PDF upload fails
- Plain text works but PDF/DOCX/PPTX errors → the image is missing `ingestion-pdf`. The production build
  includes it (`pip install ".[ingestion-pdf]"`); rebuild: `$C --profile app build server && $C --profile app up -d --force-recreate --no-deps server`.
- `413` = file over `S4F_AI_DOCUMENT_MAX_UPLOAD_MB` (default 20). `415` = unsupported type.

## `ModuleNotFoundError: httpx` (only if a custom image was built wrong)
- `httpx` is a declared runtime dep (AI adapters use it). Rebuild the server image from the current
  `server/pyproject.toml`. Do **not** strip it.

## Disk filling up
- `docker system df`; prune: `docker image prune -f && docker builder prune -f`.
- Check backup retention (`BACKUP_RETENTION_DAYS`) and log caps (already 10m×3–5 per container).

## Postgres won't start / data concerns
- `docker logs skills4future-db-1`. Never run `down -v` (deletes `db_data`). Data lives in the `db_data`
  volume; back up before any risky op (`./deploy/backup.sh`).

## Reboot recovery
- All long-running services are `restart: unless-stopped` → auto-start. If not, run the startup command in
  `OPERATIONS_RUNBOOK.md` and `./deploy/health-check.sh`.

## Escalation snapshot (attach to any issue)
```bash
docker ps -a --format '{{.Names}}\t{{.Status}}' > /tmp/diag.txt
docker logs skills4future-server-1 --tail=200 >> /tmp/diag.txt 2>&1
./deploy/health-check.sh >> /tmp/diag.txt 2>&1 || true
```
