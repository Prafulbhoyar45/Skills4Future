# Knowledge Quality Scorecard

**Date:** 2026-07-24 · Knowledge-engineering sprint. Read-only with respect to code: no architecture, LangGraph, retrieval, embedding, vector-store, prompt, frontend, backend, API or chunking change was made. Every figure is execution output.

| Dimension | Score | Evidence |
|-----------|:----:|----------|
| **Coverage** | **6.6 / 10** | 192/295 covered (66.0%); 24.4% partial |
| **Completeness** | **6.0 / 10** | 9.6% missing — but 22 of 28 are topics the source never published; one real regression (Internship 5) |
| **Freshness** | **7.5 / 10** | corpus re-verified against live site this sprint; no dated announcements exist to age |
| **Accuracy** | **9.0 / 10** | 0 hallucinations observed; 87/87 citations previously DB-verified; quarantine removed the one mislabelled document |
| **Organization** | **8.5 / 10** | 27 documents, per-domain metadata + manifests, immutable versioning, quarantine workflow |
| **Citation Readiness** | **9.0 / 10** | every grounded answer carries verifiable chunk/document/version ids; abstentions carry none |
| **Multilingual Readiness** | **8.0 / 10** | EN/HI/GU + romanised verified answering in the query's own script; corpus itself is English-only |
| **Question Coverage** | **6.6 / 10** | 66% of the 295-question benchmark |
| **Expert Coverage** | **4.7 / 10** | 7/15 expert questions covered — weakest band |
| **OVERALL KNOWLEDGE QUALITY** | **7.2 / 10** | *Good, not yet Excellent* |

## Verdict against the sprint goal
**Goal: Good → Excellent. Result: still Good (7.2/10).** Excellent is not claimed, because 34% of
benchmark questions are not fully answerable today.

## The important nuance
Of the 103 questions not fully covered, **the majority concern content the official website does not
publish**. Measured against *answerable* questions — those whose source material exists — the KB is
substantially stronger, and the internship/project core (the programme's actual substance) already
scores **88–90%**.

**Excellent is reachable via Priority 1 alone (4 actions, ~2 days, no code change)** for the
answerable universe. Beyond that, further gains depend on the programme publishing policies,
events, placement, mentor and curriculum content — and on fixing four broken navigation links.
