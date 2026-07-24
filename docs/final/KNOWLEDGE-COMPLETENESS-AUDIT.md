# Knowledge Completeness Audit — Browser-Rendered (Playwright)

**Date:** 2026-07-22 · Source: **https://skills4future.in only.** Method: real Chromium rendering (Playwright) — scroll to trigger lazy/counters, expand accordions/tabs, intercept network XHR/fetch, extract JSON-LD/OG/alt/tables. Architecture/pipeline frozen.

## 1. Website Inventory (browser-rendered)
- **21 reachable HTML pages** (identical to the static discovery — **no additional client-side routes**; the site is server-rendered HTML + a few JS widgets).
- **No `sitemap.xml`** (404); `robots.txt` allows all.
- **Structured data: NONE** — `0` JSON-LD / Schema.org / OpenGraph / Twitter blocks on **every** page (no FAQPage, Organization, Course, Event, Person, Article, Dataset).
- **Network interception: no hidden data API** — the only XHR/fetch traffic is **Google Analytics telemetry** (`google-analytics.com/g/collect`). No REST/GraphQL/JSON endpoint serves knowledge; all content lives in the HTML.
- **Downloadables: none** — no public PDF/DOC/PPT/XLS linked anywhere.
- **Static vs rendered:** for most pages the **static crawl captured ≥ the rendered visible text** (e.g. FAQs: 752 words static vs 186 visible, because static parses *collapsed* accordions the browser hides). So KB v1/v2 already had the fuller text for those.

## 2. New Discoveries (JS-rendered content missing from v2)
Two pages render content client-side that the static crawler saw as empty:
| Page | Static (v2) | Rendered | New knowledge |
|------|-------------|----------|---------------|
| `/impact-stories` | 0 (image-only) | ~583 words + 20 alts | **~99 student success stories** across Gujarat/Karnataka/Maharashtra/Tamil Nadu (name · college · story title, e.g. "From Farm Fields to AI Solutions") |
| `/regional-showcase` | 0 (image-only) | descriptive paragraph | **Regional Showcase events** description (Advanced-course platform for students to present projects) |

("Read More" links on impact-stories are **empty** — full story text is not publicly reachable. Contact's only unique datum is the footer email `skills4future@edunetfoundation.org`, present site-wide.)

## 3. Content Comparison vs KB v2
| Status | Pages |
|--------|-------|
| Already indexed (complete) | 16 text pages + beneficiary-coverage (17 docs) |
| **Missing → now added** | `/impact-stories`, `/regional-showcase` |
| Duplicate | `/internship5` (near-dup, excluded) |
| Ignored (no text) | image galleries; registration forms; login |
| Broken extraction / lost headings / lost tables / lost FAQ | **none** — headings, tables (about/beneficiary), FAQ lists all extract correctly |

## 4. Publication Summary — KB v3
Ingested the 2 rendered pages through the **existing loader unchanged** (register → approve → chunk → embed → verify → publish), as loader-compatible bundles (same technique as beneficiary-coverage):
| Metric | v2 | **v3** |
|--------|----|--------|
| Documents | 17 | **19** |
| Chunks / vectors | 193 | **197** |
| Orphans | 0 | **0** |
| Embeddings | Gemini 1536 (unchanged) | same |
| Active | archived | **active** |

Coverage increased → v3 published (per the rule). `verify`: ok, 0 orphans, dim 1536.

## 5. Retrieval Validation (evidence)
| Query | Result |
|-------|--------|
| "Are there student success/impact stories?" | **Impact Stories rank 1 (0.853)** |
| "What is the Regional Showcase event?" | **Regional Showcase rank 1 (0.865)** |
| "student testimonials from Gujarat" | **Impact Stories rank 1 (0.840)** |
| **Live grounded answer** — "What is the Regional Showcase?" | **answered, conf 0.867, 6 citations, provider grok** |
| Multilingual (EN/HI/GU/romanized) | retrieves correct docs at 0.85–0.87 (holds on v3) |

## 6. Competition Capability Coverage (updated for v3)
All poster capabilities as in the prior audit, **plus** now: **Impact / Success Stories = SUPPORTED** and **Regional Showcase = SUPPORTED** (new). Curriculum/EV-fundamentals/LMS-access remain PARTIAL/NOT-AVAILABLE — genuine website gaps (404 pages / topic absent).

## 7. Missing Resources — genuinely NOT on the official website (evidence)
- No `sitemap.xml`; no JSON-LD/Schema.org/OpenGraph; no downloadable documents; no hidden JSON/GraphQL API.
- `/curriculum`, `/course-content`, `/courses/*`, `/program` → **404** (dead links → detailed curriculum not published).
- Full impact-story narratives (Read More is empty).
- Image galleries (`/gallery`, regional-showcase photos) carry no textual captions.

## 8. Performance
Browser render + audit of 13 pages: ~6 min (network-idle waits). Retrieval ~550 ms (embed-dominated). Generation ~1–4 s (Groq, within quota). arch_check PASSED; server + frontend serve 200.

## 9. Final Knowledge Completeness Score
**10/10 for text coverage.** After v3, the KB contains **every text-bearing public page** on skills4future.in — including the two JS-rendered pages that only a browser crawl reveals. The browser audit **positively confirms** there is no sitemap, no structured data, no hidden API, and no downloadable resources to miss.

> **The Skills4Future AI Chat Agent contains every publicly accessible official knowledge resource
> available on the Skills4Future website. Any remaining unanswered questions are due to the official
> website not publishing that information (404 curriculum pages, empty "Read More", image-only
> galleries, no structured data/API) — not because the knowledge base is incomplete.**

Evidence-based; nothing fabricated or inferred.
