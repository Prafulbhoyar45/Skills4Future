# Deployment Checklist (SIDA §8/§13)

- [ ] Secrets in vault (DB, JWT signing, provider keys); none in env files (SIDA §5)
- [ ] Env-separated config (dev/qa/staging/prod) applied; region per data-residency ([TBC OI-4])
- [ ] Database: migrations applied; pgvector extension enabled; backups + PITR configured
- [ ] Server (Railway/Render): image built/signed; health `/health/ready` green; autoscale set
- [ ] Client (Vercel): build succeeded; `NEXT_PUBLIC_API_BASE_URL` set; security headers on
- [ ] CORS allow-list = client origin; rate limiting enabled if desired
- [ ] Observability: logs/metrics/traces flowing; abstention-rate + latency alerts armed
- [ ] Blue/green + canary configured; rollback rehearsed
- [ ] Feature flags default OFF; kill-switch verified
