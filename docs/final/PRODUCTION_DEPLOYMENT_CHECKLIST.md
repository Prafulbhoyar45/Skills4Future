# Production Deployment Checklist

**Date:** 2026-07-24 · Items marked ⚠️ are **NOT VERIFIED** by execution and must be proven before
production use.

## Pre-deployment

- [ ] Docker Engine 24+ with Compose v2 · **verified on 29.6.1, Linux containers**
- [ ] ≥ 15 GB disk free
- [ ] GPU available — all published latency figures are GPU-backed; CPU-only will be materially slower
- [ ] Generation-provider API key obtained
- [ ] Host ports free, or overrides set in `.env` (`CLIENT_PORT`, `SERVER_PORT`, `DB_PORT`, `CACHE_PORT`, `OLLAMA_PORT`)
- [ ] Off-host destination chosen for the `backups` volume ⚠️ **no off-host copy exists**

## Configuration

- [ ] `cp .env.example .env`
- [ ] `cp server/.env.example server/.env`
- [ ] Generation credential added to `server/.env` — **never** to a tracked file
- [ ] `POSTGRES_PASSWORD` set **before first start** (changing it later does not update the volume — F-1)
- [ ] Confirm `server/.env` and `.env` are git-ignored — **verified: both ignored**

## Deployment

- [ ] `docker compose --profile app up -d`
- [ ] `migrate` reaches `Exited (0)` · **verified**
- [ ] `ollama` reaches `healthy` (bge-m3 pulled) · **verified**
- [ ] `db`, `cache` healthy · **verified**
- [ ] `server` logs `Application startup complete` · **verified**
- [ ] `client` starts ⚠️ **NOT VERIFIED this cycle**

## Knowledge base

- [ ] `docker compose --profile bootstrap run --rm kb-bootstrap` ⚠️ **NOT VERIFIED**
- [ ] Bootstrap reports `BOOTSTRAP OK` with `vectors == chunks` ⚠️
- [ ] Confirm the bootstrapped corpus is fit for purpose ⚠️ **it differs from the benchmarked website corpus**

## Verification

- [ ] `/api/v1/health/ready` → `overall=up`, 6/6 components · **verified**
- [ ] Live query answers with citations · **verified: en/hi/gu, 6 citations each**
- [ ] Boot validation shows `embedding_space_compatible pass` · **verified**

## Backup & recovery

- [ ] `backup` service running; archive present in the `backups` volume · **verified (3.3 MB)**
- [ ] `MANIFEST` updated · **verified**
- [ ] `ops/restore.sh latest` rehearsed ⚠️ **NOT VERIFIED — do this before go-live**
- [ ] Two full restore cycles completed ⚠️ **NOT VERIFIED**
- [ ] Backups copied off-host ⚠️

## Security

- [ ] No credential in any tracked file · **verified**
- [ ] Backend fails fast without a credential · **verified**
- [ ] No secrets in logs · **verified in a prior cycle (0 across 2,394 chars)**
- [ ] `POSTGRES_PASSWORD` changed from the default
- [ ] Database port not published publicly (remove `DB_PORT` mapping in production)

## Performance

- [ ] Concurrency re-measured on this deployment ⚠️ **NOT VERIFIED — prior figures are host-run**
- [ ] Ollama replica count sized (single container measured ~25 rps)

## Sign-off

- [ ] All ⚠️ items resolved or explicitly accepted by the Board
- [ ] `FINAL_DEPLOYMENT_QUALIFICATION.md` reviewed
