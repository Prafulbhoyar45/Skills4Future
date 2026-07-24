# Platform Initialization Report — Gemini Go-Live

**Date:** 2026-07-22 · **Provider:** Google Gemini · **Result:** ✅ **FULLY OPERATIONAL**
**Stack:** Frontend http://localhost:3001 · API http://localhost:8000 · Swagger /docs · Postgres+pgvector · Redis (all local, running)

The platform now supports the full success path — **Frontend login → Authenticated chat → Retriever → Gemini → Grounded response → Citations → Confidence → Knowledge version** — with no architecture redesign. Only the deferred Gemini call-wiring was finalized (the code itself deferred it to "the deployment env"), plus configuration, seeding, and initialization.

---

## 1. Provider Verification Report

| Check | Result |
|-------|--------|
| API key loaded (via config layer) | ✅ `GOOGLE_API_KEY` → `AISettings.gemini_api_key` (alias), 53 chars, never logged |
| Gemini client initialized | ✅ `genai.configure()` from settings; 56 models visible |
| LLM reachable | ✅ `gemini-2.5-flash` → returns text, token usage, finish=stop |
| Embedding model reachable | ✅ 1536-dim vectors, L2-normalized, batch OK |
| Fail-fast | ✅ missing key / SDK → descriptive `RuntimeError` at call time; health() reports unhealthy |

**Configuration (loaded through the existing config layer, `S4F_AI_*` with generic aliases):**
```
LLM_PROVIDER=gemini            EMBEDDING_PROVIDER=gemini
LLM_MODEL=gemini-2.5-flash     EMBEDDING_MODEL=gemini-embedding-001   # see Known Issues #1
GOOGLE_API_KEY=****            # secret; git-ignored server/.env only, never committed
```
> **Deviation (external constraint):** the specified `text-embedding-004` returns **404 / not accessible** with this key. The key's available embedder `gemini-embedding-001` is used at **1536-dim** (Matryoshka `output_dimensionality`) to match the existing DB schema — **no schema change**. See Known Issues #1.

## 2. Database Seed Report

Idempotent (`server/scripts/init_seed.py`; reuses existing `seed_reference_data`). Re-run creates 0 duplicates.

| Entity | Count | Detail |
|--------|-------|--------|
| Roles | 5 | student, trainer, administrator (+ stakeholder, support_agent reserved) |
| Permissions | 10 | chat.ask, kb.read, users.manage, config.manage, … |
| RBAC mappings | 25 | admin=10 (all), trainer=5, student=4, stakeholder=3, support=3 |
| Users | 3 | admin@ / trainer@ / student@skills4future.local (stable uuid5 ids) |
| Credentials | 3 | PBKDF2-HMAC-SHA256 hashes (stdlib; default dev password) |
| Languages | 1 | en (default) |

## 3. Knowledge Publication Report

Ran the **existing** loader pipeline (no duplicate implementation), one clean pass:

| Stage | Result |
|-------|--------|
| register | 16 documents registered (0 duplicate, 0 rejected) — KB version `94f5ce7c` |
| approve | 16 approved (draft→approved) |
| embed | **192 chunks, 192 embeddings, 192 vectors** via Gemini · 0 failures · 0 retries · 145s (1.32/s) |
| index | HNSW analyzed (IndexManager) |
| verify | ok=true · 0 orphans · dimension_ok · issues [] |
| publish | ✅ KB **version 1** set `is_active=true` |

## 4. Vector Statistics (measured in Postgres)

| Metric | Value |
|--------|-------|
| Documents | 16 |
| Chunks | 192 |
| Embeddings | 192 |
| Vectors (pgvector rows) | 192 |
| Orphan chunks (no embedding) | **0** |
| Orphan embeddings (no chunk) | **0** |
| Embedding dimension | **1536** |
| Active KB versions | **1** (v1) |

## 5. Chat Verification Report

Authenticated as STUDENT (JWT with seeded uid). All answers grounded via Gemini, cited, with KB version `94f5ce7c`.

| Question | Outcome | Conf. | Citations |
|----------|---------|-------|-----------|
| What is Skills4Future? | answered | 0.94 | 6 |
| What courses are available? | answered (Foundation + Advanced) | 0.86 | 6 |
| Who is eligible for the Foundation course? | answered (17+, eng. yrs 2–4 …) | 0.92 | 6 |
| How do I enroll? | answered (enrollment links) | 0.89 | 5 |
| *(pre-publish)* What is Skills4Future? | **abstained** (no_context, conf 0.0) | — | 0 |
| Tesla Model 3 price? (out-of-KB) | "I do not have that information" — **no hallucination** | — | see KI #5 |

Grounded-or-abstain invariant holds; every answer carries provider=gemini, model=gemini-2.5-flash, kb_version, confidence, and citations.

## 6. Multilingual Test

| Query | Detected | Outcome | Note |
|-------|----------|---------|------|
| "Skills4Future kya hai?" (romanized Hindi) | en | answered, 6 cites | matched English content |
| "…कौन पात्र है?" (Devanagari Hindi) | hi | **abstained** | English-only KB + language-scoped retrieval → no same-language context |
| "…શું છે?" (Gujarati) | — | **abstained** | same as above |

The pipeline detects language and **correctly abstains** for languages with no approved content (no hallucination). Full Hindi/Gujarati answers require multilingual KB content — see Known Issues #4.

## 7. Observability

| Signal | Evidence |
|--------|----------|
| Structured logs | JSON events: `app.startup`, `http.request`, `http.slow_request`, `error.handled` |
| AI metrics (admin/metrics, RBAC-gated) | `ai_grounding_total{grounded}` 7/3 · `ai_abstentions_total{reason}` no_context 3, unfaithful 1 · `ai_turns_total{outcome}` answered 6 / abstained 4 |
| Latency | `http_request_duration_ms` histograms; chat turn ≈ 4.7s (Gemini embed + generate) |
| Embedding throughput | 1.32 vectors/sec (loader metrics) |
| Health | `/api/v1/health`, `/health/live`, `/health/ready` → 200; DB component up |

## 8. Authentication

- **JWT generation:** ✅ `sign_access_token` (HS256, iss/aud/exp) mints valid tokens.
- **RBAC:** ✅ student→`/chat` (chat.ask) = 200; student→`/admin/config` (config.manage) = **403**. Allow *and* deny verified.
- **Frontend login:** the LoginForm's **developer-token path** is the supported mechanism ("backend token issuance lands in a later phase" — its own comment). Paste a minted JWT → decode → session → chat. Full email/password `/auth/login` endpoint is deferred in the codebase — see Known Issues #2.

## Success criteria — met

Frontend login → authenticated chat → retriever → **Gemini** → grounded response → citation → confidence → knowledge version: **all verified**, no architecture modifications, existing services reused.

See **[KNOWN-ISSUES.md](KNOWN-ISSUES.md)** for deviations and deferred items, and **[RUN-STATE.md](RUN-STATE.md)** for how to restart/operate the running stack.
