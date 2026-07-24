# Official Source Inventory

**Date:** 2026-07-24 · Knowledge-engineering sprint. Read-only with respect to code: no architecture, LangGraph, retrieval, embedding, vector-store, prompt, frontend, backend, API or chunking change was made. Every figure is execution output.

Sources were **verified by HTTP request**, not assumed. Nothing in this inventory is inferred.

## Authoritative route list (extracted from the site's own navigation)

| Route | HTTP | In KB? | Notes |
|-------|:----:|:------:|-------|
| `/` (homepage) | 200 | ✅ | `Skills4Future Program \| Edunet Foundation` |
| `/about-program` | 200 | ✅ | |
| `/internship` (+ `/internship2…6`) | 200 | ✅ | 6 cohorts |
| `/fdp` | 200 | ✅ | Faculty Development Program |
| `/faqs` | 200 | ✅ | |
| `/contact` | 200 | ✅ | |
| `/gallery` | 200 | ✅ | image-only |
| `/impact-stories` | 200 | ✅ | |
| `/capstone-project-stories` | 200 | ✅ | |
| `/program-partners` | 200 | ✅ | |
| `/beneficiary-coverage` | 200 | ✅ | |
| `/regional-showcase` | 200 | ✅ | |
| **`/register`** | **200** | ❌ **NO** | **293 words. Published but never ingested — the single fixable web gap.** |
| `/login` | 200 | n/a | authentication, not knowledge |

## Advertised in navigation but **NOT PUBLISHED** (dead links — site defects)

| Route | HTTP |
|-------|:----:|
| `/student-registration` | **404** |
| `/course-content` | **404** |
| `/curriculum` | **404** |
| `/program` | **404** |

The site's own menu offers *Course Content*, *Curriculum*, *Program* and *Student Registration*;
all four return 404. **These are broken links on the official website**, not knowledge-base gaps —
no amount of ingestion work can fix them.

## Probed and confirmed absent (23 routes)
`/privacy-policy` `/privacy` `/terms` `/terms-and-conditions` `/code-of-conduct` `/events`
`/announcements` `/news` `/blog` `/registration` `/apply` `/resources` `/downloads` `/brochure`
`/student-development-program` `/sdp` `/placement` `/careers` `/mentors` `/certification` `/faq`
`/support` `/help` — **all 404.**

## Non-web official sources held in the repository
`server/knowledge_sources/` — 10 PDFs with per-file manifests and per-folder metadata. Two carry
knowledge unavailable on the website: **Student Development Program** and **Faculty Development
Program (Part 2)**. One is quarantined (`internship_2_v1.pdf`, mislabelled cross-cohort summary);
one is image-only and excluded without OCR (`faculty_development_program_1_v1.pdf`).

## Partner documentation — checked, not assumed
No official **IBM, Microsoft, AICTE or Shell** Skills4Future documentation is linked from the
official site. The brief listed these as candidate sources; **none were found**, so none are
claimed. Partner information in the KB comes solely from `/program-partners` and the internship
pages (Shell · Edunet Foundation · AICTE).
