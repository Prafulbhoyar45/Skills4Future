# Internship 6 — Cohort

> Part of the **Skills4Future Knowledge Source Repository** (`server/knowledge_sources/`). Original, canonical source documents — not chunked, embedded, or normalized in place. The ingestion pipeline reads this folder read-only. **No generated artifacts are stored here.**

## Purpose

Source documents for **Internship 6** (distinct cohort/cycle).

_Grounded example projects: Forest Fire Detection (Deep Learning), Energy Consumption, Crop & Fertilizer Recommendation, Plant Disease Detection, Agricultural Productivity._

## Knowledge Domain

`website/internships/internship_6` — an independent Skills4Future knowledge domain.

## Source

https://skills4future.in/internship6

## Priority

high (retrieval importance)

## Expected Documents

- overview.pdf
- weekly_tasks.pdf
- timeline.pdf
- eligibility.pdf
- projects.pdf
- faq.pdf

## Versioning Policy

- Originals are **immutable**; never overwrite an ingested file — add `_v(N+1)` and retain the old for provenance.
- Prefer PDF canonical; keep editable source alongside.

## Naming Convention

- lowercase `snake_case`, no spaces / no trailing spaces.
- `<domain>[_<topic|n>]_v<N>.<ext>`; `_vN` mandatory once ingested; ISO date for time-bound docs.
- one document = one file; folder name = domain name (no redundant nesting).

## Last Review

2026-07-23

---

_Do not modify ingestion, PostgreSQL, pgvector, embeddings, chunking, loaders, parsers, or APIs — source-of-truth store only._
