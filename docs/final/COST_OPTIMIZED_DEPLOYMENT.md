# Cost-Optimized Deployment Analysis — 2026-07-25

Every conclusion below is from inspected repository/config files and the live `/analytics/health`, not
assumptions.

## 1. Detected architecture (from files)

| Layer | What the repo actually uses | Evidence |
|---|---|---|
| Frontend | **Next.js 15.5.21 / React 19** (`client/`) | `client/package.json`; `netlify.toml` |
| Backend | **FastAPI 0.116 + uvicorn**, Python 3.12, LangGraph 0.3 orchestration | `server/pyproject.toml`, `server/Dockerfile` |
| Backend image weight | **Light** — no `torch`/`transformers`/`sentence-transformers` | `pyproject.toml` deps |
| Relational DB | **PostgreSQL 16** | `docker-compose.yml` (`pgvector/pgvector:pg16`) |
| Vector DB | **pgvector inside Postgres** (not a separate vector service) | `pgvector==0.3.6`, DB image |
| **Embeddings (runtime)** | **Ollama / `bge-m3`, dim 1024, self-hosted** | compose `environment:` overrides `.env`; live health `embedding_provider: ollama, model: bge-m3` |
| **Generation (runtime)** | **Groq Cloud** (OpenAI-compatible) | `.env`: `S4F_AI_LLM_PROVIDER=grok`, `GROK_BASE_URL=https://api.groq.com/openai/v1` |
| Generation failover chain | `grok:llama-3.1-8b-instant` → `grok:llama-3.3-70b-versatile` → `grok:openai/gpt-oss-120b` (circuit breaker) | `.env` `S4F_AI_GENERATION_CHAIN` |
| Inactive providers | Gemini (embedding adapter, rollback), OpenAI, Anthropic — SDKs installed, **not active** | `pyproject.toml` + settings |
| Auth | **JWT HS256 + RBAC**, stateless, seeded users | `server/app/security`, `init_seed.py` |
| Cache | **Redis** (cache seam) | compose `cache` (redis:7), `S4F_REDIS_URL` |
| Storage | **Local checksum-addressed file store** (`.knowledge-store`); object storage is a placeholder, unused; uploads are **ephemeral** (in-memory workspace, TTL 3600s) | `knowledge/storage/local.py`, `document_workspace_ttl_seconds` |
| Streaming | **SSE over HTTP** (`/chat/stream`) — **no WebSockets** | `sseClient.ts`, routers |
| Background workers | none required on the chat path (request-driven) | routers/orchestrator |

### Part 2 — the actual providers (read, not guessed)
- **Embeddings: Ollama `bge-m3` (self-hosted, 1024-dim)** — PRIMARY and the only runtime embedder. The
  `.env` still names `gemini`/1536 but **`docker-compose.yml` overrides it** (compose `environment:` wins
  over `env_file:`), and the live health endpoint confirms `ollama/bge-m3`. Gemini is a constructible
  rollback adapter only.
- **Generation: Groq Cloud** — PRIMARY `llama-3.1-8b-instant`; SECONDARY `llama-3.3-70b-versatile`;
  TERTIARY `openai/gpt-oss-120b` (all on Groq, per-target circuit breakers). Gemini/OpenAI/Anthropic are
  **not** used for generation.

> **The single cost driver:** the *only* self-hosted compute is the **Ollama embedding model**.
> Generation is already a hosted API (Groq). Everything else (FastAPI, Postgres, Redis) is light.
> `bge-m3` needs ≈2–4 GB RAM to serve embeddings (CPU is fine; no GPU needed). That RAM requirement is
> what makes most "free" PaaS tiers (256–512 MB) unable to host the stack as-is.

## 2. Free-platform analysis (Part 3) — judged against the real requirements

Requirement to keep **all features unchanged**: run a ~2–4 GB-RAM Ollama container 24/7 + Postgres/pgvector
+ a light FastAPI + Redis. Generation is external (Groq), same everywhere.

| Platform | Runs backend? | Runs Ollama (bge-m3)? | Runs Postgres+pgvector? | Sleep/cold start | Free cost | Verdict |
|---|---|---|---|---|---|---|
| **Oracle Cloud (Always Free)** | ✅ | ✅ **ARM A1: up to 4 vCPU / 24 GB RAM** | ✅ (self-host on VM) | **None** (VM) | **$0** | ⭐ Only free tier that runs the WHOLE stack incl. Ollama |
| Render | ✅ (512 MB, free) | ❌ (RAM) | ⚠️ free PG expires ~90 days | Sleeps 15 min | $0→ | Only viable if embeddings are hosted (drop Ollama) |
| Railway | ✅ | ❌ (budget/RAM) | ✅ | No | ~$5/mo (no real free tier) | Paid-ish; Ollama blows budget |
| Fly.io | ✅ (256 MB free) | ❌ (RAM) | ⚠️ unmanaged | Scale-to-zero | ~$0 | Backend-only (hosted embeddings) |
| Koyeb | ✅ (512 MB, free) | ❌ | ❌ | Sleeps | $0 | Backend-only (hosted embeddings) |
| Azure Free | ⚠️ B1S 1 GB (12 mo) | ❌ (1 GB) | ⚠️ PG Flexible 12-mo free | No | $0→ then paid | Too little RAM for Ollama; expires |
| GCP Free | ⚠️ e2-micro 1 GB | ❌ | ❌ (Cloud SQL paid) | No | $0→ | Too little RAM for Ollama |
| AWS Free | ⚠️ t3.micro 1 GB (12 mo) | ❌ | ⚠️ RDS 12-mo, pgvector ok | No | $0→ then paid | Too little RAM; expires |
| **Supabase** | — (DB only) | — | ✅ **Postgres + pgvector** (500 MB, pauses after 7-day idle) | — | $0 | ⭐ Managed vector DB for the "hosted-embeddings" path |
| **Neon** | — (DB only) | — | ✅ **Postgres + pgvector**, scale-to-zero | — | $0 | ⭐ Alt managed vector DB |
| Cloudflare | ❌ (Workers can't run FastAPI/Ollama) | ❌ | ❌ | — | $0 | Only good for DNS/SSL/Pages(frontend) |
| DigitalOcean | ✅ (droplet) | ✅ ($6+/mo, 1–4 GB) | ✅ | No | ~$6–12/mo | Cheap paid, not free |
| **VPS (Hetzner/Contabo)** | ✅ | ✅ **CX22 4 GB ≈ €4/mo** | ✅ | No | ~€4–5/mo | ⭐ Best *reliable* low-cost paid |

## 3. The two cheapest architectures

### Option A — Keep everything (self-hosted Ollama), **$0/mo**: Oracle Cloud Always-Free ARM
Run the existing `docker-compose.yml` on **one Oracle Ampere A1 always-free VM** (4 vCPU / 24 GB RAM /
200 GB): `db` + `cache` + `ollama` + `server`. Frontend on **Netlify free**. Generation on **Groq free**.
- **Zero application change.** All features (self-hosted bge-m3 embeddings, KB, Ask-PDF, analytics, LMS,
  WhatsApp layers) work exactly as today.
- **No sleep / no cold start** (it's a VM), no external embedding rate limit.

### Option B — Drop Ollama for hosted embeddings (lower complexity), **$0–5/mo**
Switch `S4F_AI_EMBEDDING_PROVIDER` to **Gemini** (or OpenAI) via config, **re-embed the KB once**, then the
backend is tiny and fits any small free tier:
- Backend → **Render/Koyeb/Fly free**; Postgres+pgvector → **Supabase/Neon free**; embeddings → **Gemini
  free (≈1000 embed req/day)** or **OpenAI `text-embedding-3-small` (~$0.02/1M tok ≈ pennies/mo)**;
  generation → **Groq free**; frontend → **Netlify**.
- **Trade-offs (stated clearly):** (1) a **one-time KB re-embed** and embedding-space migration
  (ADR-015/016 — bge-m3 1024 vs Gemini 1536 are incompatible; the code supports the switch as config +
  rebuild, no code change). (2) Every **user query now makes an external embedding call** → subject to the
  provider's rate limit (Gemini free 1000/day ≈ 1000 queries/day; OpenAI removes the cap for pennies).
  (3) Free PaaS tiers **sleep** (Render/Koyeb) → cold starts of a few seconds. In exchange you get **no
  self-managed VM, no 4 GB RAM box, simpler ops, and easy horizontal scale**.

## 4. Estimated monthly cost

| Architecture | Frontend | Backend/compute | DB/vector | Embeddings | Generation | **Total** |
|---|---|---|---|---|---|---|
| **A: Oracle Free ARM (keep Ollama)** | Netlify $0 | Oracle A1 $0 | on-VM Postgres $0 | on-VM Ollama $0 | Groq free $0 | **$0** |
| **B: Serverless + hosted embeddings** | Netlify $0 | Render/Koyeb/Fly $0 | Supabase/Neon $0 | Gemini free $0 (or OpenAI ~$1) | Groq free $0 | **$0–5** |
| Reliable paid (Hetzner VPS) | Netlify $0 | Hetzner CX22 ~€4 | on-VM $0 | on-VM Ollama $0 | Groq free $0 | **~€4–5** |

Domain (optional) ~$1/mo (or use the free `*.netlify.app` + platform subdomains). SSL is free everywhere
(Netlify auto, Let's Encrypt / Caddy on the VM).

## 5. Free-tier limitations (the honest caveats)
- **Groq free generation quota** rate-limits under load → occasional `provider_unavailable`; the system
  **abstains, never fabricates** (verified). For steady traffic, a paid Groq tier (or move generation to
  **Gemini 2.x Flash**, free ~1500 req/day) is the real availability lever. This is independent of host.
- **Oracle Free ARM**: single node (no HA); ARM A1 capacity can be hard to provision in busy regions;
  self-managed (you patch/monitor). Reclaimed only if truly idle — a running service stays up.
- **Supabase/Neon free**: DB pauses after inactivity (Supabase 7-day idle; Neon scale-to-zero) → first
  query after idle is slow.
- **Render/Koyeb free**: sleep after ~15 min → cold start; Render free Postgres expires (~90 days).

## 6. Exact deployment order

**Option A (recommended, $0, no app change):**
1. Provision an Oracle Cloud **Always-Free Ampere A1** VM (Ubuntu, 4 vCPU/24 GB), open ports 80/443.
2. Install Docker + Compose; `git clone` the repo; `cp .env.example server/.env` and set secrets
   (`S4F_DB_PASSWORD`, `S4F_SECURITY_JWT_SECRET`, `GROK_API_KEY`) — keep the Ollama embedding override.
3. `docker compose --profile bootstrap run --rm kb-bootstrap` (build the KB), then
   `docker compose --profile app up -d` (restart policies now `unless-stopped`).
4. Put **Caddy** (or nginx) in front for automatic Let's Encrypt TLS → `https://api.<domain>`.
5. Set backend CORS `S4F_SECURITY_CORS_ALLOW_ORIGINS` to the Netlify origin.
6. Deploy frontend on **Netlify** (base `client`, per `netlify.toml`); set `NEXT_PUBLIC_API_BASE_URL=https://api.<domain>/api/v1`.
7. Smoke-test: `/health`, login, one grounded chat, Ask-PDF.

**Option B (serverless, drop Ollama):** create Supabase/Neon Postgres + enable `pgvector`; set
`S4F_AI_EMBEDDING_PROVIDER=gemini` (+ key, dim 1536) or OpenAI; **re-run the KB bootstrap to re-embed**;
deploy the backend container to Render/Koyeb/Fly; then frontend on Netlify as above.

## 7. Final recommendation (Part 6) — the one I would deploy

**Option A: Netlify (frontend) + one Oracle Cloud Always-Free ARM VM running the existing compose stack
(FastAPI + Ollama/bge-m3 + Postgres/pgvector + Redis) + Groq (generation) — $0/month.**

- **Performance:** always-on VM (no cold start), local embeddings (no network hop, no external rate cap),
  4 vCPU/24 GB is generous for this light stack.
- **Reliability:** restart policies `unless-stopped`; the grounded-or-abstain contract keeps it safe under
  Groq quota. (Single-node — accept no HA at $0; add a second VM later if needed.)
- **Scalability:** headroom on the free A1; vertical room to 24 GB; can later split Ollama/DB to their own
  nodes without app changes.
- **Cost:** genuinely **$0/month** while preserving **100% of features with zero code change** — the
  stated mission.
- **Maintenance:** one `docker compose` stack you already run locally; identical to dev.
- **Developer experience:** same compose file, same `.env`, no migration, no re-embed.

**If you prefer zero server management over zero dollars**, deploy **Option B** (or a ~€4/mo Hetzner VPS
for the most reliable low-cost paid path). If Oracle ARM capacity is unavailable in your region, Hetzner
CX22 (~€4/mo) is the drop-in equivalent that also keeps Ollama and requires no app change.
