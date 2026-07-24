# Website Knowledge Sources

> Part of the **Skills4Future Knowledge Source Repository** (`server/knowledge_sources/`). Files here are **original, canonical source documents** — **not** chunked, embedded, or normalized in place. The ingestion pipeline reads this folder as a **read-only** source of truth. **No generated artifacts are ever stored here.**

## Purpose

`website/` mirrors the **information architecture of the public site** (skills4future.in). Each
subfolder is a **page-by-page canonical capture** of one website section, so a source document's
origin is traceable to the exact page it came from.

## Structure

| Subfolder | Website section |
|-----------|-----------------|
| `home/` | Homepage / landing (hero, banner, headline stats, journey teaser) |
| `about_program/` | About the Program |
| `need_for_program/` | Need for the Program (rationale) |
| `learner_journey/` | Learner Journey stages |
| `statistics/` | Published statistics & beneficiary coverage |
| `impact_stories/` | Impact / student success stories |
| `capstone_stories/` | Capstone project stories |
| `program_partners/` | Program partners (Shell–Edunet–AICTE) |
| `gallery/` | Gallery descriptions & captions |
| `faqs/` | Official website FAQ |
| `contact/` | Contact & support |
| `events/` | FDP, regional showcases, webinars |
| `announcements/` | Dated official announcements |

## Relationship to top-level thematic folders

The **top-level** thematic folders (`impact_stories/`, `gallery/`, `faqs/`, `events/`,
`announcements/`, `contact/`, …) hold **cross-cutting or aggregated** documents that may span
multiple sources or channels. The `website/` subfolders hold the **page-scoped website captures**.
When a document is a direct capture of a specific website page, store it under `website/<section>/`;
when it is a thematic compilation, use the top-level thematic folder. Each subfolder README states
its scope.

## Naming convention

- **lowercase `snake_case`**, no spaces.
- Pattern: `<topic>[_<qualifier>][_<YYYY-MM-DD>]_v<N>.<ext>`
- The **version suffix `_vN` is mandatory** once a file has been ingested.
- Add an **ISO date** (`YYYY-MM-DD`) for time-bound documents (announcements, events, cohorts).
- One document = one file; keep filenames descriptive and stable.
## Versioning policy

- **Originals are immutable.** Never overwrite a file that has been ingested — add a new `_vN`.
- Increment `_vN` on any content change; **retain superseded versions** for provenance so every Knowledge Base version is reproducible from its exact sources.
- Prefer **PDF** as the canonical archival format; keep an editable source (`.docx`/`.md`) alongside when one exists.
---

_Add documents by dropping a new versioned file into this folder. Do not modify the ingestion pipeline, PostgreSQL, pgvector, embeddings, chunking, loaders, parsers, or existing APIs — this repository is a source-of-truth store only._
