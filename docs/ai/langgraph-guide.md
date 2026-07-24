# LangGraph Guide (LLD §6)

`app/ai/graph/`. The enterprise grounding pipeline as approved.

- **state.py** — `GraphState` TypedDict threaded through nodes (carries provenance).
- **nodes.py** — async node functions + routing functions. Imports NO LangGraph → nodes
  are unit-testable standalone.
- **deps.py** — `GraphDependencies` (all components, injected) + `GraphConfig`.
- **builder.py** — imports LangGraph; wires nodes + conditional edges and `compile()`s.

## Nodes & gates
`input → language_detection → query_processing → retrieval → reranking →
grounding_validation →(pass) prompt_building → llm_generation → response_validation →(pass)
citation_generation → confidence_calculation →(answerable) output_answer → memory_update → END`

Conditional edges route to `abstain` from **grounding**, **response validation**, and
**confidence** — the three gates that guarantee grounded-or-abstain. Node failures route to
abstention (safe terminal); provider retries live in the provider layer (LLD §11). The graph
always terminates in a safe state.
