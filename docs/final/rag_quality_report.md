# PHASE I - End-to-End RAG Quality Report

**Date:** 2026-07-23 - Evidence-based; no test result is fabricated. Architecture, APIs, LangGraph, FastAPI, SQLAlchemy, pgvector schema, embeddings, chunking, prompts and frontend were **not modified**.

> **Scope:** the **live website-derived KB** (26 documents / 140 chunks). The PDF repository is not part
> of this corpus, because PHASE B is blocked.

## Volume executed
| Battery | Count |
|---------|:----:|
| Retrieval questions (scored) | **114** |
| Retrieval probes (out-of-scope, unscored) | 6 |
| Generation questions (full RAG, live LLM) | **21** plus 7 paced re-tests |
| **Total question executions** | **148** |

## Measured results
| Metric | Value |
|--------|-------|
| Retrieval accuracy@1 | **78.1%** |
| **Retrieval accuracy@3** | **93.0%** |
| **Grounded-answer rate** (expected-answerable) | **18 / 18 = 100%** |
| **Correct abstention rate** (expected-unanswerable) | **3 / 3 = 100%** |
| **Citation accuracy** | **63 / 63 = 100%** (0 hallucinated, 0 broken) |
| ANN retrieval latency | avg **46 ms** (12-51 ms) |
| End-to-end generation latency | **0.9 - 2.6 s** typical when unthrottled |
| Hallucinations observed | **0** |

### On precision and recall (honest limitation)
Accuracy@1 and accuracy@3 are reported as the measured retrieval-precision proxies. **Classical
precision and recall over an exhaustively relevance-labelled corpus were NOT computed**, because that
requires per-query ground-truth relevance labels for all 140 chunks, which do not exist for this
corpus. No such numbers are invented here.

### Infrastructure limits encountered (not quality defects)
| Limit | Effect | Handling |
|-------|--------|----------|
| Gemini free tier **100 embed requests/min** | diagnostic burst produced `429` -> `ai.retrieval.failed` -> abstain | diagnostics paced; pipeline untouched |
| Groq **429 Too Many Requests** | 7 queries fell back (grok -> ollama, which is absent) -> abstain | re-ran paced -> **7 / 7 answered** |

Both were confirmed from server logs, reproduced, and resolved. Neither indicates a knowledge-base,
retrieval or citation defect. Importantly, under provider failure the system **abstained rather than
hallucinating**, which is the desired safety behaviour.

### Operational finding (identified and fixed during validation)
Starting the API **without** sourcing the runtime environment file (`/tmp/s4f_env.sh`) produced 100%
abstention with `ai.retrieval.failed` in about 18 ms, because `run_local.py` does not load that file.
Restarting with the environment sourced restored full function. **Recommendation:** have the launcher
load its environment file explicitly, or document it as a required start step. No code was changed.
