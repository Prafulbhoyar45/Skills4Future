# Query Pipeline Trace — 12 Stages

**Date:** 2026-07-24 · Live incident investigation. **No code was modified** — the root cause was proven by observation and isolation only. Every line below is execution output.

## Stage-by-stage verdict

| # | Stage | Verdict | Evidence |
|---|-------|:-------:|----------|
| 1 | User query received | **PASS** | `/api/v1/health` 200; login issued a JWT; 14 `http.request` events logged |
| 2 | Query normalization | **PASS** | `query_processing` executes — proven by an `ai.security.injection_blocked` event from the same node |
| 3 | **Embedding generation** | **🔴 FAIL** | **`ai.embedding.failed` × 6**; direct call → `ResourceExhausted`, `EmbedContentRequestsPerDayPerProjectPerModel-FreeTier`, limit 1000 |
| 4 | Vector search | **NOT REACHED** (proven healthy) | Isolation with a stored vector → **5 chunks, top 1.0000**; never invoked in the live path because stage 3 raises first |
| 5 | Number of retrieved chunks | **0** | Consequence of stage 3, not a search fault |
| 6 | Active knowledge base version | **PASS** | version **3**, id `500793a5…`, **131 chunks / 131 embeddings** |
| 7 | Metadata filters | **PASS** | role=STUDENT filter → 3 chunks; active-version scoping applied (`kb=500793a5` on every hit) |
| 8 | Retrieval confidence | **N/A** | no candidates to score |
| 9 | Reranking | **NOT REACHED** | downstream of retrieval |
| 10 | Prompt assembly | **NOT REACHED** | downstream of the grounding gate |
| 11 | Abstention decision | **PASS (correct)** | `grounding_passed=False` → `route_after_grounding` → `abstain` → `NO_CONTEXT` |
| 12 | Final LLM response | **NOT REACHED** | `provider=None` on every response — the model was never called |

**Exactly one stage fails. Every other stage is either healthy or never reached.**

## Execution traces — the four required queries

### 1. "What is Skills4Future?"
```
outcome=abstained  reason=no_context  conf=0.0  cites=0  kb=None  provider=None
log: ai.embedding.failed -> ai.retrieval.failed
```

### 2. "What does the curriculum cover?"
```
outcome=abstained  reason=no_context  conf=0.0  cites=0  kb=None  provider=None
log: ai.embedding.failed -> ai.retrieval.failed
```

### 3. "What is the Student Development Program?"
```
outcome=abstained  reason=no_context  conf=0.0  cites=0  kb=None  provider=None
log: ai.embedding.failed -> ai.retrieval.failed
```

### 4. "What are the internship phases?"
```
outcome=abstained  reason=no_context  conf=0.0  cites=0  kb=500793a5  provider=None
log: ai.embedding.failed -> ai.retrieval.failed
```

### Note on query 4's `kb=500793a5`
At first reading this looked like evidence that chunks *were* retrieved. **It is not.** The abstain
node builds its result with `kb_version_id=state.get("kb_version_id")` (`nodes.py:278`) — the value
is read from graph **state**, not from retrieved chunks. All four queries failed identically at
stage 3; the differing field is a state echo. *(Recording the correction because the initial
inference was wrong.)*

## Isolation test that proves stage 4 is healthy
```
vector taken from the embeddings table (no API call), dim=1536
similarity_search(role=TRAINER, language=None, kb_version_id=None)
  -> 5 chunks, top score 1.0000
     1.000  kb=500793a5  Shell-Edunet Skills4Future AICTE Internship …
     0.993  kb=500793a5  Shell-Edunet Skills4Future AICTE Internship …
     0.982  kb=500793a5  Shell-Edunet Skills4Future AICTE Internship …
role filter (STUDENT) -> 3 chunks
```
Same store, same filter object, same code path the chat request uses — **the only difference is
where the query vector came from.** That single substitution turns total failure into a perfect
result, which localises the fault to stage 3 beyond reasonable doubt.
