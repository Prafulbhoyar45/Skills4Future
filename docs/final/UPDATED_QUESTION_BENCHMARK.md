# Updated Question Benchmark — Status Changes

**Date:** 2026-07-24 · Priority-1 knowledge execution. **No** architecture, retrieval, embedding, LangGraph, prompt, API, frontend, backend or chunking change was made. Every figure is execution output.

Benchmark unchanged (295 authored, 291 scored) so before/after are directly comparable.

## Every question that changed status: **15**

| # | Question | Before | After | Attributed to |
|---|----------|:------:|:-----:|:-------------:|
| 1 | Can first-year students apply? | partial | **covered** | A3 |
| 2 | Can working professionals join? | **missing** | **covered** | A3 |
| 3 | Which branches are eligible? | partial | **covered** | A3 |
| 4 | What time commitment is expected from participants? | **missing** | partial | A3 |
| 5 | Is prior AI knowledge mandatory? | **missing** | **covered** | A3 |
| 6 | What modules are covered? | **missing** | partial | A2 |
| 7 | What are the dates for Internship 1? | partial | **covered** | A3 |
| 8 | What are the dates for Internship 2? | partial | **covered** | A3 |
| 9 | What are the dates for Internship 3? | partial | **covered** | A3 |
| 10 | What are the dates for Internship 4? | partial | **covered** | A3 |
| 11 | What are the dates for Internship 5? | partial | **covered** | A3 |
| 12 | What are the dates for Internship 6? | partial | **covered** | A3 |
| 13 | What AI/ML projects are available? | partial | **covered** | A3 |
| 14 | How long is the SDP? | partial | **covered** | A4 |
| 15 | What if I do not complete the course? | **missing** | **covered** | A2 |

**Transitions:** missing → covered **4** · missing → partial **2** · partial → covered **9**.
**No question regressed.**

## Notable wins
* *"Can working professionals join?"* and *"Is prior AI knowledge mandatory?"* went **missing →
  covered** — previously unanswerable eligibility questions.
* All six *"What are the dates for Internship N?"* questions became covered, because the eligibility
  matrix cross-references each cohort's cycle document.
* *"How long is the SDP?"* became answerable purely because the **acronym** is now indexed beside the
  full name — exactly the effect A4 was designed for.

## Still missing after Priority 1 (23 questions)
Overwhelmingly the topics whose sources are unpublished: privacy/terms/code-of-conduct, events and
announcements, downloadable resources, placement and careers, mentor model. **The assistant abstains
on these, which remains the correct behaviour.**
