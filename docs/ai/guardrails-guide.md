# Guardrails Guide (AIEO §9) — NEVER weaken these

`app/ai/guardrails/`. The grounded-or-abstain enforcers.

- **GroundingGate** — before generation: no relevant context (empty / below threshold) →
  abstain, **the LLM is never called** (FR-2.4).
- **HallucinationGuard** — after generation: entailment-by-overlap faithfulness check
  (provider-independent; LLM-judge seam). Unsupported → abstain (NFR-5).
- **ResponseValidator/InputValidator/OutputValidator** — scope/safety gates.
- **PromptInjectionDetector/JailbreakDetector** — placeholders (FR-3.4; hardened in safety phase).
- **PolicyEngine** — out-of-scope/advice-domain refusal (FR-3.3).
- **build_abstention** — the single constructor for safe abstention results (consistent,
  never carries citations, never fabricates).

Abstention is a first-class successful outcome, never an error.
