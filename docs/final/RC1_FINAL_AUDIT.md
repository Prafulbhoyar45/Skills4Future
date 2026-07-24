# RC1 Final Audit — Skills4Future Enterprise AI Assistant

**Audit date:** 2026-07-23 · **Board:** external enterprise architecture review · **Method:** read-only inspection + live execution. Every figure is execution output. No code, prompt, schema, API or configuration was modified during this audit.

# VERDICT: ❌ **NOT READY**

Two **CRITICAL** defects make deployment and rollback impossible in their current state. The
platform's *engineering* is genuinely strong — the runtime works, is grounded, cited and
multilingual — but an external board cannot certify a system that **cannot be version-controlled or
rebuilt from its own repository**. Both blockers are mechanically fixable (hours, not weeks); a
re-audit after remediation would very likely return ⚠ READY WITH CONDITIONS.

---

## Section scores

| # | Section | Score | Basis (execution evidence) |
|---|---------|:----:|----------------------------|
| 1 | Enterprise Architecture | **8.5** | 0 upward dependencies (`app.api` never imported by ai/knowledge); AI layer framework-free (0 fastapi imports); 9 modules / 13,892 LOC; PDF connector added in 3 files — extensibility proven |
| 2 | Knowledge Repository | **7.5** | 10 PDFs, 10 manifests, 23 metadata, 25 READMEs, 0 orphans, sha256 dedup, `index.json`, `KB_VERSION.md`. Penalised: mislabelled doc ingested; image-only doc unusable; PDF corpus duplicates website corpus |
| 3 | Ingestion Framework | **8.0** | Shared `Connector` contract; PDF reuses normalize/clean/metadata/validate/build/save; unified CLI `--source website\|pdf\|all`; checkpointing present. Penalised: loader version semantics (below) |
| 4 | Chunking | **8.0** | 204 chunks, avg 884 chars, size 1000/overlap 150, **0 empty, 0 malformed, 0 HTML leakage**. Penalised: 13 exact-duplicate content groups; no semantic dedup |
| 5 | Embeddings | **9.0** | **204/204 embedded**, 1536-dim uniform, **0 failures, 0 retries**; real provider abstraction (gemini/grok/ollama adapters). Penalised: no pipeline-layer backoff for provider 429 |
| 6 | Vector Store | **9.5** | HNSW `vector_cosine_ops` (m=16, ef_construction=64); 204 vectors; **0 orphans**; ANN **46 ms**; uniqueness on (chunk_id, embed_model_version); role/language/kb filters verified |
| 7 | Retrieval | **6.5** | **REGRESSION**: accuracy@1 **78.1% → 67.5%**, accuracy@3 **93.0% → 86.8%** after PDF ingestion; `home` domain **75% → 37.5%**. Latency 46 ms excellent; grounding + abstention correct |
| 8 | Multilingual | **9.0** | EN/HI/GU/Roman-HI/Roman-GU: retrieval 90.9%@3; generation answers **in the query's own script** with 5–6 citations |
| 9 | Citation Engine | **9.5** | **87/87 citations DB-verified valid** across batteries (63 + 24); **0 hallucinated, 0 broken, 0 wrong-version**; abstentions return 0 citations |
| 10 | Frontend | **6.0** | Serves 200, SSE streaming with 401 re-auth, citations render. Penalised: **2 failing RBAC nav tests**, **3 TypeScript errors**, only **7 test files / 13 tests** |
| 11 | Backend | **8.0** | Versioned `/api/v1`, strict Pydantic (`extra="forbid"`), RBAC deps in 7 modules, middleware stack, structured JSON logs + correlation ids. Penalised: health checks only config+DB; retrieval errors logged without exception detail; no `/metrics` |
| 12 | Security | **6.5** | 0 hardcoded secrets; `.env` ignored; PBKDF2-SHA256 **240k iterations** + timing-safe dummy hash; strict validation; security headers; body limit. Penalised: **weak default JWT secret with no production guard**; **prompt-injection guardrail is an explicit placeholder** |
| 13 | Performance | **8.0** | ANN 46 ms; end-to-end 0.9–2.6 s; server RSS **165 MB**; DB 14 MB. Penalised: `/health` **~218 ms**; `http.slow_request` events observed; embedding 1.25 vec/s (free tier) |
| 14 | Operations | **4.0** | 193 documentation files; Dockerfiles for client+server; compose (db/cache/server/client); CI workflows + CODEOWNERS + dependabot + PR template. Penalised: **no version control**, **no schema migrations**, observability stubbed, no backup/recovery procedure |

---

## Aggregate scores

| Dimension | Score |
|-----------|:----:|
| **Overall Engineering** | **7.7 / 10** |
| **Overall Architecture** | **8.5 / 10** |
| **Overall Production Readiness** | **5.0 / 10** |
| **Overall Maintainability** | **7.0 / 10** |
| **Overall Enterprise Quality** | **6.5 / 10** |

---

## CRITICAL findings (deployment blockers)

### C-1 — The repository is not under version control
```
$ git rev-parse --is-inside-work-tree
fatal: not a git repository (or any of the parent directories): .git
```
There is no `.git` directory. Consequences: **no rollback, no release tagging, no code review, no
audit trail, no traceability of what is deployed.** The project ships `.github/workflows/ci.yml`,
`security.yml`, `release-gate.yml`, `branch-validation.yml`, `CODEOWNERS` and `dependabot.yml` —
**none of which can ever execute**. Governance exists on paper only.

### C-2 — Database schema is not reproducible from the repository
```
$ ls server/migrations/versions/*.py        -> 1 file: 0001_enable_extensions.py
$ grep -l create_table server/migrations/versions/*.py  -> (no matches)
$ SELECT count(*) FROM information_schema.tables WHERE table_schema='public';  -> 34
```
**34 tables exist in the running database; zero are created by any migration.** The only migration
enables the `vector` extension. A clean environment provisioned from this repository would start with
no tables and the application would fail. There is also no `create_all` fallback in `app/` or
`scripts/` — the live schema was materialised by an out-of-band action.

---

## HIGH findings

| ID | Finding | Evidence |
|----|---------|----------|
| H-1 | **Weak default JWT secret with no production fail-fast guard** | `jwt_secret: str = "dev-only-insecure-secret-change-me"`; **no `field_validator`/`model_validator` exists anywhere in `settings.py`**. Deploying without `S4F_SECURITY_JWT_SECRET` silently yields forgeable tokens, despite `get_settings()` documenting "fail-fast startup" |
| H-2 | **Prompt-injection protection is an explicit placeholder** | `app/ai/guardrails/injection.py`: *"PLACEHOLDERS … conservative heuristic stubs … NOT a substitute for the real classifier"* — 4 hardcoded markers. Indirect prompt injection via retrieved content is a top-tier RAG risk |
| H-3 | **Website and PDF corpora duplicate each other → measured retrieval regression** | Topical twins now co-exist: *Capstone Project Stories* ↔ *Skills4Future Capstone Project Stories*; *Faculty Development Program* ↔ *FDP (Part 2)*; *Impact Stories* ↔ *Skills4Future Impact Stories*; *Program Partners* ↔ *Skills4Future Program Partners*; plus a PDF *Homepage Overview*. accuracy@1 fell **78.1% → 67.5%**, `home` **75% → 37.5%**. SHA256 dedup cannot detect semantic duplication |
| H-4 | **Test suite fails and misses its own coverage gate** | `3 failed, 83 passed, 8 skipped, 2 errors`; collection `ImportError: cannot import name 'ComponentHealth' from 'app.health'`; **coverage 41.57% vs the project's configured 70% gate → FAIL**. Frontend: `2 failed / 11 passed`, and the failures are the **role-aware (RBAC) nav tests** |

---

## MEDIUM findings

| ID | Finding |
|----|---------|
| M-1 | `internship_2_v1.pdf` — mislabelled cross-cohort summary, now ingested under the title "Internship 2" (see Special Review) |
| M-2 | Loader version semantics: `register` mints a new KB version while `DocumentService.register` attaches to the **active** version; completing an additive load required retargeting the loader checkpoint file |
| M-3 | Provider rate limits (Gemini 100 embed req/min; Groq 429) degrade the system to abstention under burst load; no pipeline-layer backoff |
| M-4 | `faculty_development_program_1_v1.pdf` is image-only (0 extractable characters) → correctly detected and excluded, but that knowledge is absent from the KB |
| M-5 | Observability is stubbed: no `/metrics` endpoint, OpenTelemetry optional, metrics described as "attached in a future phase" |
| M-6 | `run_local.py` does not load its environment file; starting without it degrades the system to **100% abstention** with only `ai.retrieval.failed` logged (no exception detail) |

---

## Verified strengths (certified)

- **Architecture discipline is real.** Zero upward dependencies; the AI layer imports no web framework. Adding an entire new ingestion source (PDF) touched **3 files** and required no change to normalization, chunking, embedding, retrieval, LangGraph, APIs or schema. That is a genuinely extensible design.
- **Citation integrity is exemplary.** 87/87 citations verified in the database — 0 hallucinated, 0 broken. Abstentions return no sources.
- **Grounded-or-abstain holds under failure.** When providers 429'd, the system **abstained rather than hallucinating**.
- **Vector layer is production-grade.** HNSW cosine, 0 orphans, 46 ms ANN, model-version uniqueness.
- **Documentation is exceptional** — 193 markdown documents.

---

## Path to certification

| Step | Blocker cleared |
|------|-----------------|
| 1. `git init`, commit, protect branches, enable the existing workflows | C-1 |
| 2. Autogenerate + review an Alembic migration for all 34 tables; verify on a clean database | C-2 |
| 3. Add a settings validator rejecting the default JWT secret when `environment == production` | H-1 |
| 4. De-duplicate the corpora: choose one canonical source per topic (website **or** PDF), re-publish, re-measure retrieval | H-3 |
| 5. Repair the 5 failing tests + `ComponentHealth` import; raise coverage toward the 70% gate | H-4 |
| 6. Replace the injection placeholder with a real classifier before untrusted-content exposure | H-2 |
