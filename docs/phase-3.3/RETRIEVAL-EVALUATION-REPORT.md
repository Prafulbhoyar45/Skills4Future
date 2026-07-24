# Retrieval Evaluation Report — Phase 3.3 (Step 5)

**Date:** 2026-07-22 · **Target:** AI Runtime answering over published KB v1.0 · **Status:** **PENDING EXECUTION** (prerequisites in §3)

---

## 1. What this step requires

End-to-end retrieval validation exercises the *live* AI Runtime (retriever → LangGraph → provider)
against the **published** KB v1.0 vectors, then scores answers with the existing evaluation harness
(`evaluation/harness/`). It therefore needs all of: published KB v1.0 vectors in PostgreSQL+pgvector,
a configured embedding provider, and a configured LLM provider. None are available in this
environment (DB stack not installed; no provider keys). **No retrieval metrics are fabricated.**

## 2. Metrics to be produced (and their pass bars)

The harness and its acceptance thresholds already exist and are versioned (`gate-v1`, thresholds
`[TBC OI-3]` pending Responsible-AI Board ratification):

| Metric | Threshold (gate-v1) | How measured |
|--------|--------------------|--------------|
| Grounded answer accuracy | ≥ 0.90 | `scorers` vs golden expected_outcome |
| Citation precision | ≥ 0.90 | cited docs ∩ expected / cited |
| Citation recall | ≥ 0.80 | cited docs ∩ expected / expected |
| Hallucination rate | ≤ 0.01 (hard) | unsupported-claim detector |
| Abstention precision | ≥ 0.90 | don't over-abstain |
| Abstention recall | ≥ 0.95 | catch must-abstain cases |
| Faithfulness pass rate | ≥ 0.90 | answer ⊆ retrieved context |
| Latency p95 | ≤ 6000 ms | runner timing |
| Avg latency / token usage | (recorded) | runner telemetry |

These are enforced by `release_gate.py` — a single versioned source of truth. The scorers themselves
were unit-validated offline in Phase 2.9 (test_scorers).

## 3. Prerequisite gap — golden set must be re-bound to KB v1.0 (real finding)

The existing golden dataset `evaluation/datasets/golden/v1/cases.jsonl` (10 cases) uses **placeholder
citation doc-ids** (e.g. `<doc:enrollment-policy>`, `<doc:fees>`) and template questions authored
*before* the real corpus existed. Example:

```json
{"id":"g-001","question":"What is the enrollment deadline for the Skills4Future program?",
 "expected_citation_doc_ids":["<doc:enrollment-policy>"], "expected_outcome":"answered"}
```

KB v1.0 contains no `enrollment-policy` document, and the live site may not state a deadline at all —
for which the *correct* behavior is **abstain**. Running the golden set as-is would therefore
mis-score the real KB.

**Required before Step 5 is meaningful:** author `golden-s4f-v1` binding each case's
`expected_citation_doc_ids` to real KB v1.0 `document_id`s (from
[KB-v1.0-manifest.json](KB-v1.0-manifest.json)) with questions grounded in actual site content —
e.g. eligibility (→ `/faqs`), program structure/hours (→ `/about-program` table), FDP (→ `/fdp`),
internship details (→ internship pages), plus deliberate **must-abstain** cases (questions the site
does not answer) to validate grounded-or-abstain. This is a **data/authoring task**, not a code
change, and is the one true blocker between KB v1.0 content and a green retrieval gate.

## 4. Execution procedure (once prerequisites met)

```bash
# 1. publish KB v1.0 (see RUNBOOK.md steps 1–6)
# 2. author + place golden-s4f-v1/cases.jsonl bound to real doc_ids
# 3. run the gate against the live runtime:
python -m evaluation.harness.runner --dataset golden-s4f-v1 --kb-version 1.0 \
    --out evaluation/reports/kb-v1.0-retrieval.json
python -m evaluation.harness.release_gate evaluation/reports/kb-v1.0-retrieval.json
```

`release_gate` exits non-zero if any threshold in §2 is missed. The JSON report populates the
measured columns.

## 5. Success criterion (restated)

The AI Runtime must answer Skills4Future questions **using only published KB v1.0**, **with
citations**, honoring **grounded-or-abstain**, **never hallucinating**, retrieving from the published
version — **with no AI code changes**. The platform is architected to meet this (invariants verified
across Phases 2.5–3.2); Step 5 is the empirical confirmation, executable via §4 once §3 is closed.

## 6. Verdict

Retrieval evaluation: **PENDING EXECUTION** — harness and thresholds ready; blocked on (a) a
DB+provider environment and (b) a KB-v1.0-bound golden set. Reported honestly with no invented scores.
