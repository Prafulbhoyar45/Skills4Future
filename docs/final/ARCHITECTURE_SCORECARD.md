# Architecture Scorecard — RC1

**Audit date:** 2026-07-23 · **Board:** external enterprise architecture review · **Method:** read-only inspection + live execution. Every figure is execution output. No code, prompt, schema, API or configuration was modified during this audit.

## Quality attributes

| Attribute | Score | Evidence |
|-----------|:----:|----------|
| **Modularity** | **9.0** | 9 cohesive modules: api 38 · ai 38 · knowledge 40 · ingestion 42 · infrastructure 30 · security 4 · observability 3 · middleware 5 · config 2 files (13,892 LOC) |
| **Separation of concerns** | **9.0** | `app.api` is imported by **no** domain/AI module; `fastapi` appears in **no** ai/knowledge file — the AI layer is framework-free and independently testable |
| **Dependency direction** | **8.0** | No upward dependencies. Deduction: 27 ai/knowledge files import `app.infrastructure` directly rather than through ports |
| **Extensibility** | **9.5** | Adding an entire ingestion source (PDF) required **3 files** and **zero** changes to normalization, chunking, embedding, retrieval, LangGraph, APIs or schema — extensibility demonstrated, not asserted |
| **Maintainability** | **6.5** | Strong docs (193 files) and clear structure, but no VCS, 5 failing tests, 41.6% coverage, and prompt-version drift that tests failed to catch |
| **Overall Architecture** | **8.5** | |

## Industry benchmark — engineering quality, not feature count

| Dimension | This platform | Microsoft Copilot RAG / Azure AI Search | AWS Bedrock KB | LangChain / LlamaIndex enterprise examples |
|-----------|---------------|------------------------------------------|----------------|---------------------------------------------|
| Layering discipline | **Above par** — framework-free AI core, enforced direction | Comparable | Comparable | **Better than typical** (reference apps commonly leak framework types into domain logic) |
| Connector abstraction | **At par** — one contract, shared stages, proven by a second source | At par | At par (managed connectors) | Better than typical |
| Grounding + abstention | **Above par** — abstains under provider outage rather than hallucinating | At par | At par | Above typical |
| Citation verifiability | **Above par** — 87/87 verified against the database | At par | At par | Above typical (examples rarely verify citation integrity) |
| Immutable KB versioning | **At par** | At par | At par | Above typical |
| **Release governance** | **Far below par** — no VCS, dead CI, no migrations | Managed/enforced | Managed | Below par is common, but VCS is universal |
| **Observability** | **Below par** — stubbed, no `/metrics` | Full telemetry | Full telemetry | At par |
| **Security hardening** | **Below par** — placeholder injection defence, weak secret default ungated | Hardened | Hardened | At par |
| **Test maturity** | **Below par** — failing suite, 41.6% coverage | Enforced gates | Enforced gates | Below par is common |

### Board summary
The **application architecture is genuinely competitive with commercial RAG platforms** — in
layering discipline and citation verifiability it is *better* than most reference implementations.
What separates it from an enterprise-certifiable system is **not design ability but engineering
governance**: version control, schema migrations, security hardening, telemetry and test integrity.

That is an encouraging failure mode: the hard part (architecture) is done well; the remaining gaps
are mechanical and well understood.
