# AI Architecture Guide (Phase 2.5)

The internal AI runtime (`server/app/ai/`). **Grounded-or-abstain, citation-required, no
hallucination** — enforced by **code gates**, not prompt wording. Exposes NO public/REST/
SSE/chat/frontend — only the internal `AIOrchestrator` facade for Phase 2.6.

## Subpackages (phase taxonomy)

| Package | Purpose |
|---------|---------|
| `providers/` | `LLMProvider`/`EmbeddingProvider` ports, registry, router (fallback), factory, adapters (Gemini/OpenAI/Claude/Ollama) + Mock |
| `tokenization/` | Provider-independent token estimator + budget |
| `embeddings/` | Embedding service, cache, version metadata, dimension validation, batch, retry |
| `retrieval/` | pgvector vector store, filters (role/lang/lifecycle/version), retriever (Vector; Keyword/Hybrid placeholders), index manager, similarity |
| `reranking/` | Reranker port + non-LLM score model + fallback |
| `prompting/` | Immutable, hashed, versioned prompt templates + manager/registry |
| `memory/` | Windowed conversation context (summarization placeholder) |
| `guardrails/` | **GroundingGate, HallucinationGuard**, response/input/output validators, injection/jailbreak placeholders, policy engine, abstention builder |
| `citations/` | Citation generator + resolver (verify, no fabrication) |
| `confidence/` | Evidence-weighted confidence + abstention threshold |
| `language/` | Detector, locale resolver, normalizer, router (translation placeholder) |
| `evaluation/` | Golden/regression hooks + quality-metric interfaces (no execution) |
| `cost/` | Token accounting + budget hooks |
| `telemetry/` | AI metrics + per-node tracing spans |
| `graph/` | LangGraph state, nodes, deps, builder |
| `orchestrator/` | `AIOrchestrator` facade (internal port) |

> "validation" from the phase list is realized in `guardrails/` (ResponseValidator/
> InputValidator/OutputValidator) alongside the grounding/faithfulness gates for cohesion.

## The invariant (how it is enforced)

```
input → language → query → retrieval → reranking → [GROUNDING GATE]
                                                       │ fail → ABSTAIN (no LLM call)
                                                       ▼ pass
                          prompt → generate → [RESPONSE VALIDATION + HALLUCINATION GUARD]
                                                       │ fail → ABSTAIN
                                                       ▼ pass
                                   citations → [CONFIDENCE] → answer | ABSTAIN
```
Three gates route to abstention. An answered result **always** carries citations + KB
version + prompt version + confidence (reconstructable — AICD §12).

## Guides
[Providers](provider-guide.md) · [LangGraph](langgraph-guide.md) · [Prompts](prompt-guide.md) ·
[Retriever](retriever-guide.md) · [Guardrails](guardrails-guide.md) · [Evaluation](evaluation-guide.md) ·
[Operational](operational-guide.md)

## Runtime notes
LangGraph + provider SDKs are dependencies; provider SDKs are an **opt-in** extra
(`.[ai-providers]`) — the runtime imports without them and a `MockProvider` drives tests.
`build_graph` (builder) imports LangGraph; node functions do not (unit-testable standalone).
