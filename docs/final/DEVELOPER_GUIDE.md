# Developer Guide — v1.0.0

## Stack
FastAPI + SQLAlchemy (async) + pgvector + LangGraph (backend); Next.js 15 / React 19 + Tailwind + Zustand (frontend). Self-hosted bge-m3 embeddings (Ollama); Groq generation with provider failover.

## Layout
`server/app/{ai,api,business,channels,lms,infrastructure,config,observability}` · `client/{app,features,services,hooks,store,components}`.

## Architecture invariants (CI-enforced: `scripts/arch_check.py`)
- Routers are **thin** — no direct import of AI/retrieval/prompt/vector/guardrail internals; delegate to the orchestrator or a business service.
- `app.ai` never imports `app.api`/`app.business`; domain depends only on stdlib/ports. No import cycles. Grounded-or-abstain contract present.

## Adding a channel (e.g., email/SMS)
Implement a thin adapter that normalizes input → maps identity → calls `build_orchestrator(...).answer(...)` → formats output. **Never** build a second AI pipeline. See `app/channels/whatsapp` as the template.

## Adding an LMS connector
Implement `LMSProvider` (`app/lms/provider.py`), register it in `build_lms_provider`, select via `S4F_LMS_PROVIDER`. Keep it read-only; identity is the authenticated user only.

## Tests & gates
`pytest tests` (backend) · `tsc --noEmit` · `eslint` · `vitest` · `next build` · Playwright. Run `scripts/arch_check.py` from the repo root. Code baked into the image → rebuild + `--force-recreate` to deploy.
