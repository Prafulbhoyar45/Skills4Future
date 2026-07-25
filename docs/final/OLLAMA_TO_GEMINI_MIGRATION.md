# Ollama → Gemini Embedding Migration — 2026-07-25

**Feasibility: YES — implemented and validated live.** The self-hosted Ollama embedding dependency is
removed; embeddings are now the hosted **Gemini** API (`gemini-embedding-001` @ 1536). **Groq generation
is unchanged.** No business logic, architecture, or frontend behaviour changed.

## Why it was safe (Phase 1–3 findings, from inspected code + DB)
- **Embedding provider is fully abstracted:** `EmbeddingProvider` protocol + `build_embedding_adapter()`
  + `EmbeddingService`; `GeminiEmbeddingAdapter` already existed (Matryoshka `output_dimensionality`).
- **Config-driven swap:** `S4F_AI_EMBEDDING_PROVIDER` / `_MODEL` / `S4F_DB_EMBEDDING_DIMENSION`.
- **Schema already supports it (ADR-016):** `embeddings` table has BOTH `vector VECTOR(1536)` (Gemini)
  and `vector_1024 VECTOR(1024)` (bge-m3), each with its own **HNSW cosine index**. Retrieval picks the
  column automatically via `vector_column_for(len(query_vector))` → 1536→`vector`. **No schema change.**
- **`CHECK exactly-one-vector` + `UNIQUE(chunk_id, embed_model_version)`** let a chunk hold a bge-m3 row
  AND a Gemini row → the migration is **additive and reversible**.
- **Gemini API verified working live**: `embedContent … outputDimensionality=1536` → 200, 1536-d vector.

## Phase 2 — migration-analysis answers (evidence-based)
| # | Question | Answer |
|---|---|---|
| 1 | Embedding provider abstracted? | **YES** (adapters + service + protocol) |
| 2 | Swap via configuration alone? | **YES** for config; **+ a KB re-embed** (different vector space) + the genai SDK in the image |
| 3 | Python code modified? | **No app/business logic.** Files: `server/pyproject.toml` (add `google-generativeai`), `server/app/config/settings.py` (embedding **defaults** → gemini/1536), 3 stale test assertions, + a new one-off script `server/scripts/reembed_gemini.py` |
| 4 | LangGraph changes? | **None** |
| 5 | FastAPI changes? | **None** |
| 6 | Docker changes? | Deployment only: new `deploy/docker-compose.gemini.yml` (no `ollama`/`ollama-init`, no `ollama_models` volume); the production image now installs the genai SDK |
| 7 | PostgreSQL schema changes? | **None** |
| 8 | pgvector schema changes? | **None** — the `vector(1536)` column + HNSW index already exist |
| 9 | Redis changes? | **None** |
| 10 | Frontend changes? | **None** |

## Phase 3 — vector database
- Column: `embeddings.vector VECTOR(1536)` (Gemini) — already present. Distance: **cosine** (HNSW
  `vector_cosine_ops`, m=16, ef_construction=64). bge-m3 lives in `vector_1024` (kept for rollback).
- Gemini dimension: `gemini-embedding-001` emits **1536** via Matryoshka → matches the existing column.
  **No dimension/column change.** A **KB re-embed is sufficient** (and required, since bge-m3 1024 and
  Gemini 1536 are different vector spaces).

## Phase 4 — implementation (executed)
1. Added `google-generativeai==0.8.3` to `server/pyproject.toml` (runtime dep of `GeminiEmbeddingAdapter`).
2. Set embedding **defaults** to `gemini` / `gemini-embedding-001` (dimension already 1536) so the image
   defaults to the Ollama-free architecture.
3. `server/scripts/reembed_gemini.py` — reused the app's `EmbeddingService`+`GeminiEmbeddingAdapter` to
   **re-embed the 131 active-KB chunks** into `embeddings.vector` (tag `gemini:gemini-embedding-001`),
   **keeping** the bge-m3 rows. Flipped the active `kb_version` provenance to gemini/1536.
   - Executed: `131/131` chunks now have a Gemini vector; `597` total embedding rows (466 + 131).
4. Rebuilt the production server image (now includes genai) and ran it on Gemini config.

## Phase 5 — deployment (Ollama-free)
- **`deploy/docker-compose.gemini.yml`** (new): db + cache + migrate + server + backup. **No `ollama`,
  no `ollama-init`, no `ollama_models` volume.** Server env = gemini/1536; generation stays Groq.
- Updated `.env.example` (removed `OLLAMA_PORT` + bge-m3; added Gemini) and `deploy/.env.production.example`
  (Gemini embeddings + explicit Groq generation).
- Server Dockerfile already installs `ingestion-pdf`; base deps now include the genai SDK.

## Phase 6 — validation (executed)
| Check | Result |
|---|---|
| Server on Gemini | provider=gemini, model=gemini-embedding-001, dim=1536, **healthy** |
| Health probes | `/health`, `/live`, `/ready` → **200** |
| Authentication | login OK |
| **Grounded chat via Gemini** | 3/3 `answered · knowledge_base` — 6/5/6 citations, conf 0.88/0.76/0.81 |
| Vector search | Gemini query → 1536 `vector` column via HNSW → correct chunks |
| Analytics | `db=ok · vectors=597 · kb_v=4 · embed=gemini/gemini-embedding-001` |
| Unit tests (embedding/config/provider/space/adapter) | **78 passed** |
| Full suite | **290 passed, 14 skipped**; 11 integration tests fail on `httpx.ConnectError` **only in the ephemeral bind-mount test harness** — proven identical with the pre-migration `ollama` provider and with keys unset ⇒ **not a migration regression** (the live server validates the full path) |

Honest note: the `analytics/health` embedding probe can transiently report the provider `down` under the
Gemini **free-tier per-minute rate limit**, even though embedding functionally succeeds (chats return
citations). `/health/ready` is not gated on it.

## Rollback (instant, non-destructive)
bge-m3 rows in `vector_1024` are retained. To revert: set `S4F_AI_EMBEDDING_PROVIDER=ollama`,
`S4F_AI_EMBEDDING_MODEL=bge-m3`, `S4F_DB_EMBEDDING_DIMENSION=1024`, restore `kb_version` provenance to
ollama/1024, and run the Ollama compose. No data loss.

## Phase 7 — cost (Ollama-free stack)
Removing the 2–4 GB-RAM Ollama service means the backend fits standard small/free tiers.

| Platform | Runs backend? | Sleep/cold start | Free cost | Suitability |
|---|---|---|---|---|
| **Koyeb** | ✅ 512 MB web service | sleeps (free) | $0 | ⭐ good for low traffic |
| **Render** | ✅ 512 MB | sleeps ~15 min; free PG expires ~90d | $0→ | good; pair with Neon/Supabase PG |
| **Fly.io** | ✅ 256–512 MB | scale-to-zero | ~$0 | good; needs shared-cpu tuning |
| **Railway** | ✅ | none | ~$5/mo (trial then usage) | reliable, small cost |
| **Google Cloud Run** | ✅ scales to zero | cold start ~1–2 s | free tier generous (2M req) | ⭐ great fit for a stateless FastAPI |
| **Azure Container Apps** | ✅ scale-to-zero | cold start | free grant | good |
| **Supabase** | Postgres+**pgvector** (DB only) | pauses after 7-day idle | $0 | ⭐ managed vector DB |
| **Neon** | Postgres+**pgvector** (DB only) | scale-to-zero | $0 | ⭐ managed vector DB |
| **Cloudflare** | ❌ (Workers can't run FastAPI) | — | — | DNS/frontend only |

**Recommended Ollama-free architecture (cheapest, keeps all features):**
- **Frontend:** Netlify (Next.js) — $0
- **Backend:** **Google Cloud Run** (or Koyeb) — container scales to zero; ~$0 at low traffic
- **DB + Vector:** **Neon** (or Supabase) Postgres + pgvector — $0
- **Embeddings:** **Gemini** `gemini-embedding-001` — free tier (mind the per-day/per-minute limits)
- **Generation:** **Groq** — free tier (paid for steady traffic)
- **Cache (optional):** Upstash Redis free / or drop (cache seam)

**Estimated monthly cost: $0** at low traffic (all free tiers), scaling to a few dollars only under load.
The Oracle ARM VM is **no longer required** — its sole purpose (running Ollama's RAM) is eliminated.

## Free-tier caveats (honest)
- **Gemini embeddings** free tier has per-minute + per-day request limits → every user query = 1 embed
  call. Fine for low traffic; provision a paid Gemini tier (or Vertex) for scale. This is the trade for
  removing the self-hosted RAM requirement.
- **Groq** generation free-tier daily caps remain (system abstains, never fabricates).
- Serverless backends (Cloud Run/Koyeb/Render free) **sleep/cold-start**; managed free Postgres pauses
  when idle → occasional first-request latency.
