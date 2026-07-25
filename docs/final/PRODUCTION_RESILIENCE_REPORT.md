# Production Resilience Report

**Date:** 2026-07-24 · Scope: operational hardening only. Architecture, LangGraph topology, RAG
pipeline, retrieval, chunking, prompts, vector database, knowledge base and frontend are unchanged.

## Headline finding — a latent defect that made every answer an abstention

While validating the outage fix, the assistant was found to be **incapable of answering any
question**, independent of both quota failures.

`response_validation` writes `_validation_pass`; `route_after_validation` reads it.
`confidence_calculation` writes `_answerable`; `route_after_confidence` reads it. **Neither key was
declared in `GraphState`.** LangGraph coerces the state handed to a callable annotated
`state: GraphState` down to that schema, so both routes read `None` and took their `abstain` branch
unconditionally. The graph could never reach `output_answer`.

Proven by A/B on identical calls — the only difference being whether the route callables carried
the `state: GraphState` annotation:

```
route signature 'annotated' saw _undeclared = None      <- production
route signature 'plain'     saw _undeclared = True

WRAP=True  call1..3: answered   cites=6      (unannotated wrappers)
WRAP=False call1..3: abstained  NO_CONTEXT   (production, unwrapped)
```

The two quota outages masked it completely: while embeddings were dead every query already
abstained at stage 2, so no healthy query ever exercised the routing. It also explains why the
earlier `END_TO_END_RUNTIME_TRACE.md` reported `ANSWERED` — that trace ran under node wrappers that
accidentally bypassed the defect. That report now carries a correction.

**Fix:** declare `_validation_pass: bool` and `_answerable: bool` in `GraphState`. Both were
previously written with `# type: ignore[typeddict-unknown-key]` — the type checker had been
reporting this defect all along and the suppression hid it. Those suppressions are removed.

**After the fix, unwrapped production code:** `answered` 3/3, 6 citations, confidence 0.935.

This is a schema completion, not a redesign: no node, route, prompt or retrieval behaviour changed.

## What else was hardened

| # | Weakness (evidence) | Change | Verification |
|---|---------------------|--------|--------------|
| 1 | Routes read undeclared state keys → every query abstained | Declared both keys; removed the suppressions that hid it | `tests/ai/test_graph_state_contract.py` (4 tests, incl. one pinning the LangGraph behaviour the contract relies on) |
| 2 | `build_embedding_adapter` silently returned `MockEmbeddingProvider` for every non-Gemini provider; also feeds the ingestion loader | Fail fast; mock only behind explicit `S4F_AI_ALLOW_MOCK_EMBEDDINGS` | `tests/ai/test_embedding_adapter_guard.py` (10) |
| 3 | Nothing verified the runtime embedding model against the stored vectors | Boot check comparing `embed_model_version` + dims; fatal on mismatch | `tests/core/test_boot_validation.py` |
| 4 | Readiness reported UP during a 100% chat outage | Independent health for embedding provider, generation provider, KB and vector search; any DOWN ⇒ NOT READY | `tests/ai/test_provider_governance.py` + live evidence |
| 5 | No provider capability check at startup | One real embedding + one minimal generation call at boot | live boot output |
| 6 | Provider failures invisible (`ai.retrieval.failed` logged with no cause) | Failure kind recorded and logged per call; per-query diagnostic record | live evidence below |
| 7 | No quota visibility | Groq's own `x-ratelimit-*` headers recorded as metrics; thresholds warn | live metrics |
| 8 | Benchmarks spent the serving quota (root cause of BOTH outages) | Credential profiles; non-production profiles refused production keys; benchmark script refuses to run without its own | `tests/ai/test_provider_governance.py` + script guard |
| 9 | No pre-user detection | `scripts/preflight_check.py` — 11 checks, non-zero exit on user impact | live run, exit 1 during the outage |

## Fatal vs non-fatal at boot — a deliberate split

**Fatal (refuse to start):** unknown provider, unsupported provider, missing credentials, mock
embeddings in production, vector-space mismatch, production environment on non-production
credentials. None self-heal, and serving under them yields wrong answers rather than errors.

**Non-fatal (start, report NOT READY):** provider quota exhaustion. It is transient and
self-healing; refusing to start would crash-loop the service and prevent recovery when the window
resets. Readiness carries the truth instead.

## Live evidence — readiness during the actual outage

```
BEFORE boot capability check          AFTER boot capability check
  OVERALL degraded is_ready=False       OVERALL down  is_ready=False
    embedding_provider degraded           embedding_provider  down   quota exhausted (429 ...)
    generation_provider degraded          generation_provider up
    knowledge_base      up                knowledge_base      up     version 500793a5: 131 chunks, 131 embeddings
    vector_search       up                vector_search       up     ANN search returned 5
```

Previously this same state reported `status=UP, is_ready=True`.

## Verification summary

| Gate | Result |
|------|--------|
| Backend tests | **196 passed, 9 skipped** (was 159 — 37 added) |
| `ruff check .` (CI scope) | **All checks passed** |
| `ruff format --check .` | 292 files already formatted |
| mypy | **115 errors** (baseline 117 — reduced, not suppressed) |
| Validation matrix | **13/13 PASS** |
| Preflight during outage | exit **1**, `gemini_embedding_quota FAIL` |

> **Note on the earlier CI claim.** Previous cycles reported lint green using
> `ruff check app/ tests/`. CI runs `ruff check .`, which also covers `scripts/` — where 5 real
> violations were outstanding. All are fixed; lint is now green at CI scope.

## Residual risks (recorded, not fixed — no evidence justifies acting now)

| ID | Risk |
|----|------|
| **R-1** | Fallback chain `[grok, ollama]` is non-functional (ollama not installed): ~3.8 s of retries, then abstain. Backlog **M-06**. |
| **R-2** | Boot capability check spends 1 embedding request per process start. Negligible against 1000/day, but it scales with replica count and restart rate. |
| **R-3** | Readiness reports DEGRADED (not READY) when no traffic has been observed and boot verification is disabled. Deliberate — an unproven provider must not be advertised as ready. |
| **R-4** | Gemini reports no rate-limit headers, so remaining embedding budget is unobservable until a call fails. Nothing is inferred; the gap is stated rather than filled with an estimate. |
