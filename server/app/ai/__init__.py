"""Enterprise AI Layer (Phase 2.5, LLD §6 / AIEO).

The internal AI runtime: provider abstraction, embeddings, vector retrieval, reranking,
prompting, memory, the LangGraph grounding pipeline, guardrails, citations, confidence,
language services, evaluation hooks, and cost/telemetry.

Prime invariant (enforced by code, not prompts): **grounded-or-abstain, citation-required,
no hallucination**. The graph structurally cannot emit an ungrounded answer — three nodes
(Grounding Validation, Response Validation, Confidence Calculation) route to abstention.

Exposes NO public/REST/SSE APIs, no chat, no frontend — only the internal
``AIOrchestrator`` facade for Phase 2.6 to consume.
"""
