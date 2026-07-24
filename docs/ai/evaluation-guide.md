# Evaluation Guide (AIEO §6/§7)

`app/ai/evaluation/`. Hooks only — **no benchmark execution** this phase.

- `GoldenCase` — question → expected answer/citations (dataset hook, AIEO §8).
- `QualityMetrics` — grounded-accuracy, faithfulness, citation precision/recall, retrieval
  precision/recall, hallucination rate, abstention correctness (AIEO §7).
- `OfflineEvaluator` (port) — implemented by the repo-root `evaluation/` harness later.
- `EvaluationService` — registers golden + regression cases; the harness owns execution
  (dependency inversion). Evaluation is a **release gate** (SRS AC-11) run in CI.

The embedding model + numeric thresholds are TBC (OI-8/OI-3); the golden dataset is the
highest-priority artifact before go-live (ARB).
