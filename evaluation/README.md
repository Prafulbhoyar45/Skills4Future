# evaluation/

**Purpose (AIEO §6, §8):** golden datasets and the AI evaluation harness — the
**release gate** for every AI-affecting change (SRS AC-11, AIEO §14).

## Structure (populated in the AI/Testing phase)

```
evaluation/
├── datasets/        # Versioned golden question→answer→citation sets (per language)
├── harness/         # Offline + online evaluators (grounded-accuracy, faithfulness,
│                    #   citation precision/recall, abstention correctness, safety)
└── reports/         # Generated eval reports (git-ignored where large)
```

## Why this exists early

The ARB flagged **golden-dataset creation as the highest-value early workstream**
(ARB §13) because it is the long-pole for the AI Layer and Testing phases.

## Phase discipline

- **Phase 2.1 (now):** placeholder only — no datasets or evaluators yet.
- **Open dependency:** language set (OI-1), thresholds (OI-3), embedding model (OI-8)
  must be decided before datasets are authored.

> Datasets are **versioned artifacts** (AIEO §11). Changes are reviewed — they define "correct".
