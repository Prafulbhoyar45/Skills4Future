# Website Inventory & Gap Analysis — skills4future.in

**Date:** 2026-07-22 · Source of truth: **https://skills4future.in only.** Method: live BFS link discovery (no sitemap exists — all `sitemap*.xml` return 404; `robots.txt` = `Disallow:` i.e. everything allowed).

## Step 1 — Complete website inventory (21 reachable HTML pages)

| URL | Title | Category | Extraction | KB status |
|-----|-------|----------|-----------|-----------|
| `/` | Skills4Future Program \| Edunet Foundation | Program overview | prose + beneficiary counters (JS, static=0) | **Indexed** |
| `/about-program` | About Program | Courses/curriculum | 264w, 6 headings, **2 tables**, 2 lists | **Indexed** |
| `/beneficiary-coverage` | Beneficiary Coverage | Impact/outreach | **4 tables** (trained/colleges/FDP, FY24-25 & 25-26) | **Indexed (NEW in v2)** |
| `/faqs` | FAQs | FAQ | **752w, 20+ numbered FAQs, 8 lists** | **Indexed** |
| `/fdp` | Faculty Development Program | Trainer support | 704w | **Indexed** |
| `/program-partners` | Program Partners | Partners | thin (15w) | Indexed (thin, 1 chunk) |
| `/capstone-project-stories` | Capstone Project Stories | Capstone | 408w | Indexed (2 capstone-term chunks) |
| `/gallery` | Gallery | Media | thin (14w) | Indexed (thin, 1 chunk) |
| `/contact` | Contact us | Support | thin (31w) | Indexed (thin, 1 chunk) |
| `/internship` … `/internship6`, `*-2025-26` (8 pages) | Internship | Internship/projects | 1.9k–2.7k w each | **Indexed (8 docs, ~167 chunks)** |
| `/impact-stories` | Impact Stories | Media | **0 text (image-only)** | **Ignored — no extractable text** |
| `/regional-showcase` | Regional Showcase | Media | **0 text (image-only gallery, Gujarat/Karnataka)** | **Ignored — no extractable text** |
| `/advanced-student-registration` | Advanced registration | Form | form only | **Ignored (registration form; PII policy)** |
| `/foundation-student-registration` | Foundation registration | Form | form only | **Ignored (registration form; PII policy)** |
| `/login` | Login | Auth | auth page | **Ignored (auth)** |
| `/internship5` | Internship | Internship | near-duplicate | **Duplicate (near-dup removed)** |

Non-HTML public resources: **89** (CSS + ~85 gallery/regional images). Images have no meaningful `alt`
captions in the static HTML → no extractable text.

## Broken links on the official site (found during discovery — 404)
The site **links to pages that do not exist**: `/curriculum`, `/course-content`, `/program`,
`/student-registration`, and `/courses/<project>` (5). **Consequence:** a detailed standalone
**curriculum / course-content** page is **NOT AVAILABLE on the official website** (the links are dead).
Course info exists only on `/about-program` (course names + hours) and `/faqs`.

## Step 2 — Gap analysis (inventory vs KB v1)
| Finding | Detail | Action |
|---------|--------|--------|
| **Missing page** | `/beneficiary-coverage` — real outreach tables (4,468 Advanced trained; 24,266 Foundation trained; 1,834 colleges; FDP) — was **orphaned** (its only nav link is HTML-**commented-out**; page still returns 200 publicly) | **Added in v2** (seeded crawl) |
| **Stray document** | KB v1 had a "DMIT" doc with **0 chunks** (mis-registration noise) | **Removed in v2** |
| **Image-only pages** | `/impact-stories`, `/regional-showcase` → 0 extractable text | Correctly excluded; reported NOT AVAILABLE as text |
| **Thin pages** | contact / gallery / program-partners = 1 chunk each (the pages themselves are sparse) | Content limitation, not extraction bug |
| **Over-representation** | 8 internship pages ≈ 167/192 chunks (near-duplicate project lists) | Noted; dedup caught `/internship5` |
| **Extraction quality** | Verified good: `/about-program` & `/beneficiary-coverage` tables extract with full cell data; `/faqs` extracts 20+ Q&A + lists; headings preserved | **No extractor change needed** |

## Conclusion
The only genuine coverage gap was `/beneficiary-coverage` (added in v2). Everything else on the site is
either already indexed, image-only (no text), a form/auth page, or a broken link. **The KB now covers
100% of the text-bearing public pages on skills4future.in.**
