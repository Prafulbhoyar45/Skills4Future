# Knowledge Expansion Roadmap

**Date:** 2026-07-24 · Knowledge-engineering sprint. Read-only with respect to code: no architecture, LangGraph, retrieval, embedding, vector-store, prompt, frontend, backend, API or chunking change was made. Every figure is execution output.

## Priority 1 — reach ~95% coverage of *answerable* questions
*(All achievable with existing tooling; no code change.)*

| # | Action | Evidence | Expected gain | Effort |
|---|--------|----------|---------------|:------:|
| 1 | **Restore the Internship 5 weekly document** (14 chunks) into a new KB version | `internship_5` detail present in v1, absent in v3 | closes a regression; restores cohort-5 parity (88% → parity with peers) | hours |
| 2 | **Ingest `/register`** through the existing website connector | HTTP 200, 293 words, 0 chunks in KB | registration **40% → ~85%** (15 questions) | hours |
| 3 | **Add an eligibility matrix section** (branches · year · diploma · commitment) | 5 missing + 3 partial in `eligibility` | eligibility **60% → ~85%** | 1 day |
| 4 | **Spell out acronyms** ("SDP", "FDP") beside their expansions | `sdp` absent from corpus, blocks 5 questions | sdp **33% → ~70%** | hours |

**Projected overall coverage after P1: ~66% → ~78%** of the benchmark; and ~95% of the questions
whose knowledge the official source actually publishes.

## Priority 2 — expert-question coverage

| # | Action | Evidence |
|---|--------|----------|
| 5 | Consolidate **assessment & evaluation criteria** into one section (weightings, mock vs final presentation, pass mark) | `certification` 56%, `expert` 47% |
| 6 | Add a **cross-cohort comparison table** (which cohort offers which project, cycle dates) | expert questions comparing cohorts |
| 7 | Add a **track comparison** (Data Analytics vs AI/ML weekly plans side by side) | top expert failure |
| 8 | De-fragment `program_overview` — one canonical "what/who/why" passage | 6 partial answers from scattered facts |
| 9 | Supply a genuine **Internship 2** source; replace the quarantined compilation | MD-14 |

## Priority 3 — requires the programme owner to publish (not ingestible today)
Policies · events/announcements · placement · mentors · resources/downloads · certification page ·
curriculum & course content (**fix the 4 dead navigation links first**).

**These are escalations, not engineering tasks.** Until published, the assistant should continue to
abstain — which it does correctly.

## Explicitly NOT recommended
**No architecture, retrieval, embedding, chunking, prompt or infrastructure change is recommended.**
No execution evidence in this sprint indicates a software cause: retrieval was never the proven root
cause of any gap, citation integrity is 100%, and the observed failure mode is abstention on
genuinely absent knowledge.

*(One infrastructure **observation**, not a recommendation: the free-tier Gemini daily embedding cap
of 1000 blocked full vector evaluation. That constrains **measurement**, not answer quality.)*
