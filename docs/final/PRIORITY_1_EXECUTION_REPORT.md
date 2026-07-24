# Priority-1 Execution Report

**Date:** 2026-07-24 · Priority-1 knowledge execution. **No** architecture, retrieval, embedding, LangGraph, prompt, API, frontend, backend or chunking change was made. Every figure is execution output.

> ### Publication status — staged, not yet live (stated plainly)
> The four documents are **built, validated and staged**; the KB version has **not** been published.
> Publishing requires embedding the new chunks, and the Gemini free tier is at its **daily** cap:
> `EmbedContentRequestsPerDayPerProjectPerModel-FreeTier, limit: 1000` (verified twice this cycle).
>
> This is an **infrastructure quota limit, not a knowledge defect**. Everything else — content
> recovery, ingestion, authoring, validation, and the full before/after measurement — is complete,
> because the coverage analyser is corpus-based and needs no embeddings.

## Actions executed

| # | Action | Output | Size | Chunks* | Source of truth |
|---|--------|--------|:----:|:------:|-----------------|
| **A1** | Restore Internship 5 weekly detail | `Internship 5 — Weekly Milestones & Project Details` | 11,794 chars | 14 | **Recovered from archived KB v1** (blob `417c95bb…`) — original pre-chunk text, not a reconstruction |
| **A2** | Ingest the official `/register` page | `Register \| Skills4Future Program` | 1,314 chars | 2 | `https://skills4future.in/register` (HTTP 200) via the **existing WebsiteConnector** — same extract/normalize/clean path as every other page |
| **A3** | Structured eligibility matrix | `Skills4Future — Eligibility Matrix` | 2,884 chars | 4 | **Derived only from official text already in the KB** (internship pages + FDP page) |
| **A4** | SDP/FDP terminology expansion | `Skills4Future — Programme Terminology and Acronyms` | 2,373 chars | 3 | **Derived only from official programme text already in the KB** |

\* chunked with the **frozen production chunker** (`FixedSizeChunkStrategy`, size 1000 / overlap 150) — the exact configuration the loader would apply. **23 chunks total.**

**Validation:** the loader's own `read_manifest` accepts the staged set — `valid: True, entries: 4, rejected: 0`.

## Grounding discipline
A3 and A4 contain **no invented facts**. Every eligibility row restates published text — *"Age: 17+"*,
*"Pursuing degree in computer science, IT, electronics, mechatronics, and related fields"*,
*"commit required hours for program in addition to regular academics"*, *"exposure to programming is
preferred but not mandatory"*, *"access to computer/laptop with an internet connection"* — and the
FDP criteria restate *"Faculty members should be from the AICTE-approved institutions in Engineering
Streams…"*. A3 also carries an explicit **"Not published by the official source"** section listing
what cannot be answered (quotas, international students, diploma-only, working professionals), so the
document itself prevents over-claiming.

## Result

| Metric | Before | **After** | Δ |
|--------|:------:|:---------:|:--:|
| Covered | 192 (66.0%) | **205 (70.4%)** | **+13** |
| Partial | 71 | 63 | −8 |
| **Missing** | 28 | **23** | **−5** |

*(291 of the 295 benchmark questions score; 4 reduce to zero content terms after stopword removal.)*

## Per-action attribution — measured in isolation

| Action | Questions improved | Reaching COVERED | Verdict |
|--------|:-----------------:|:----------------:|---------|
| **A3 — eligibility matrix** | **12** | **11** | **dominant contributor** |
| A2 — `/register` | 2 | 1 | modest but real |
| A4 — terminology | 1 | 1 | modest; unlocks acronym queries |
| **A1 — Internship 5 restore** | **0** | 0 | **no term-level gain — see below** |

## ⚠️ A1 measured +0 — and that is a metric limitation, not a reason to drop it

**Evidence:** the active KB contains **7 chunks** with the Week-2/DAX weekly content — **all from
other cohorts** — while only **2 chunks** are attributed to Internship 5.

The corpus metric asks *"do these terms exist somewhere?"* Because weekly plans are near-identical
across cohorts, the terms already exist — via cohorts 1–4 and 6. What is **broken is attribution**: a
user asking about *Internship 5's* weekly milestones is currently served another cohort's document.

**A term-presence metric structurally cannot see a provenance error.** Only vector retrieval plus
generation can — and both are quota-blocked today. A1 is therefore retained: it repairs a regression
this programme introduced (RC3 de-duplication deleted the document), restoring cohort-5 parity with
every other cohort. Its value will be demonstrable in the next cycle's retrieval run.

## Topic movement

| Topic | Before | After | Δ |
|-------|:------:|:-----:|:--:|
| **eligibility** | 60% | **80%** | **+20** |
| **sdp** | 33% | **50%** | **+17** |
| internship_1 … internship_6 | 88% | **100%** | +12 each |
| projects | 90% | **100%** | +10 |
| certification | 56% | 62% | +6 |

All six internship cohorts and the projects topic reach **100%**.

## To publish (one command, when quota resets)
```
python scripts/run_cli.py register --output .kb-p1-additions   # then approve / embed / verify / publish
```
The staged set uses connector id `website:skills4future.in` and passes the loader's manifest reader
unchanged. **KB v3 remains active and untouched until publication**, preserving rollback.
