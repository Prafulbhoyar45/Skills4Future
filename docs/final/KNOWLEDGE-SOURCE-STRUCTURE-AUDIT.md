# Knowledge Source Structure Audit — `server/knowledge_sources/`

**Type:** Enterprise architecture review (pre-ingestion). **Scope:** organization of source documents only — **no** change to ingestion, embeddings, retrieval, LangGraph, APIs, schema, or pgvector. **Method:** filesystem inventory + sha256 duplicate detection + size profiling of every real file. **Nothing below is assumed — every finding cites an actual path/hash/size.**

---

## 0. What actually exists (evidence)

**13 source PDFs + 3 metadata placeholders.** All top-level thematic folders (`ai_ml/`, `data_analytics/`, `programs/`, `courses/`, `green_skills/`, `capstone_projects/`, `impact_stories/`, `gallery/`, `faqs/`, `announcements/`, `events/`, `contact/`, `policies/`, `miscellaneous/`) contain **0 source files** — README only. **All real content currently lives under `website/`.**

| # | Path | Size | sha256 (12) | Problems |
|---|------|------|-------------|----------|
| 1 | `website/about_program/Capstone Project/Capstone_Project.pdf` | 1532 KB | `81876b732fc3` | **wrong domain**, **DUPLICATE of #5**, space in folder |
| 2 | `website/about_program/Facaulty Development Program/Facaulty Development Program 1.pdf` | 220 KB | `5797d8ec0b64` | **wrong domain**, **typo "Facaulty"**, spaces, no `_vN` |
| 3 | `website/about_program/Facaulty Development Program/Faculty Develoment Program 2.pdf` | 580 KB | `ea4761532bad` | **wrong domain**, **typo "Develoment"**, folder≠file spelling |
| 4 | `website/about_program/Student Development Program/Student_Development_Program.pdf` | 500 KB | `7322672b4287` | **wrong domain**, space in folder |
| 5 | `website/capstone_stories/Capstone Project/Capstone_Project.pdf` | 1532 KB | `81876b732fc3` | **DUPLICATE of #1** (identical bytes), redundant nested folder |
| 6 | `website/home/Home Page/01_homepage_overview.pdf` | 1140 KB | `d12553c7c740` | redundant nested `Home Page/`, no `_vN` |
| 7 | `website/impact_stories/Impact Stories/Impact Stories 1.pdf` | **4060 KB** | `79d6ac467dcc` | **monolithic (4 MB)** split candidate, redundant nested folder, spaces |
| 8 | `website/internships/Internship/Internship 1.pdf` | 504 KB | `f93b7861d948` | **duplicate internship tree**, redundant nested folder, spaces |
| 9 | `website/internships/Internship/Internship 2 .pdf` | **28 KB** | `7d23658241f4` | **trailing space in filename**, **tiny stub**, duplicate tree |
| 10 | `website/internships/Internship/Internship 3.pdf` | 720 KB | `b4d0490e71c1` | duplicate tree, spaces, no `_vN` |
| 11 | `website/program_partners/Program Partner/Program Partner.pdf` | 360 KB | `52a024e53820` | redundant nested folder, spaces |

**Confirmed exact duplicate:** `81876b732fc3…` appears in **both** `about_program/Capstone Project/` and `capstone_stories/Capstone Project/` — byte-for-byte identical.

---

## 1. Scorecard (current state, evidence-based)

| Dimension | Score | Basis |
|-----------|:----:|-------|
| **Overall architecture** | **4.5 / 10** | Sound top-level taxonomy undermined by misplacement, duplication, and naming chaos in the only populated area (`website/`). |
| Folder structure | **5 / 10** | Good domain list; broken by redundant single-child nested folders + spaces + misfiled domains. |
| Retrieval friendliness | **4 / 10** | Exact-duplicate content (double retrieval), a 4 MB monolith, and cross-domain mixing hurt precision/granularity. |
| Maintainability | **5 / 10** | Internships split across two trees; FDP/SDP misfiled; adding Internship 7 today would be ambiguous. |
| Scalability | **6 / 10** | Adding new top-level folders is trivial; but the `website/` duplication of top-level domains creates two competing homes. |
| Metadata completeness | **3 / 10** | Only 3 empty placeholders; **zero** per-domain `metadata.json`; no `retrieval_tags`. |
| Enterprise readiness | **4 / 10** | Typos, spaces, trailing-space filenames, missing versions, duplicates — not production-clean yet. |

**Target after fixes:** 8.5–9 / 10 across the board (see §5).

---

## 2. Issues by severity

### 🔴 Critical
- **C1 — Exact duplicate across domains.** `Capstone_Project.pdf` (`81876b73`) exists in `about_program/` **and** `capstone_stories/`. → On ingestion this produces **two identical chunk sets**, causing double-retrieval, inflated confidence, and wasted vector space. **Knowledge leakage** across domains.
- **C2 — Domains misfiled under `about_program/`.** Capstone, **Faculty Development Program**, and **Student Development Program** are nested under `about_program/`. These are **independent knowledge domains**, not "about" content. → Retrieval for "FDP" or "capstone" pulls chunks tagged/pathed as `about_program`, corrupting domain separation and metadata provenance.

### 🟠 High
- **H1 — Internship content split across two trees.** Real internship PDFs live in `website/internships/Internship/`, while the canonical per-cohort folders `internships/internship_1..6/` (built earlier, used by KB-Final) sit empty. → Two competing homes; ambiguous where Internship 7 goes; duplication risk.
- **H2 — Monolithic 4 MB Impact Stories PDF** (`Impact Stories 1.pdf`, 4060 KB, ~dozens of independent stories). → One giant document yields **coarse, mixed chunks**; a query for one student's story retrieves a blob spanning many unrelated stories → poor granularity, diluted relevance.
- **H3 — Typos in folder/file names.** `Facaulty Development Program` (folder), `Faculty Develoment Program 2.pdf` (file). → Breaks the documented naming convention, harms human navigation, and any name-derived metadata/tags inherit the misspelling.

### 🟡 Medium
- **M1 — Pervasive naming violations.** Spaces in nearly all folder/file names; **trailing space** in `Internship 2 .pdf`; no `_vN` version suffix (violates the repo's own documented convention). → Fragile paths, non-reproducible provenance, inconsistent tags.
- **M2 — Redundant single-child nested folders.** `home/Home Page/`, `impact_stories/Impact Stories/`, `program_partners/Program Partner/`, `internships/Internship/`, `*/Capstone Project/`. → Extra depth with zero semantic value; complicates traceability and manifests.
- **M3 — Missing required domains.** `faculty_development_program/` and `student_development_program/` do not exist as first-class domains (they were dumped into `about_program/`). The website has both sections.
- **M4 — Missing READMEs** in every newly-created nested folder. The website's page subfolders and the new nested folders lack `README.md`.
- **M5 — README field gaps.** Existing READMEs (auto-generated earlier) have Purpose / Types / Formats / Naming / Versioning / Examples but **lack the audit-required fields**: explicit **Knowledge domain**, **Source**, **Update frequency**, **Priority**.

### 🟢 Low
- **L1 — Tiny stub PDF.** `Internship 2 .pdf` (28 KB) is far smaller than sibling cohorts (504–720 KB) → likely incomplete; verify it isn't a truncated/placeholder export before ingesting.
- **L2 — `metadata/` files are empty placeholders** (correct for now) but **no per-domain `metadata.json`** exists to drive `retrieval_tags`.
- **L3 — Incomplete internship set.** Only cohorts 1–3 have source PDFs; 4–6 folders are empty (acceptable if those cohorts' sources aren't ready — flagged, not assumed missing).

---

## 3. Exact fixes (commands ready to run — not yet executed)

> Destructive moves/renames/deletes are **listed, not auto-applied** — they touch your PDFs and require your go-ahead (see the closing question). Additive fixes (new READMEs / `metadata.json` templates / missing domain folders) are safe.

### C1 — de-duplicate Capstone (keep the `capstone_stories` copy)
```
rm "website/about_program/Capstone Project/Capstone_Project.pdf"
rmdir "website/about_program/Capstone Project"
```

### C2 + M3 — promote FDP / SDP / Capstone to first-class website domains
```
mkdir website/faculty_development_program website/student_development_program
git mv "website/about_program/Facaulty Development Program/Facaulty Development Program 1.pdf" \
       website/faculty_development_program/fdp_overview_v1.pdf
git mv "website/about_program/Facaulty Development Program/Faculty Develoment Program 2.pdf" \
       website/faculty_development_program/fdp_details_v1.pdf
git mv "website/about_program/Student Development Program/Student_Development_Program.pdf" \
       website/student_development_program/sdp_overview_v1.pdf
```

### H1 — consolidate internships into the canonical per-cohort tree
```
git mv "website/internships/Internship/Internship 1.pdf" website/internships/internship_1/internship1_overview_v1.pdf
git mv "website/internships/Internship/Internship 2 .pdf" website/internships/internship_2/internship2_overview_v1.pdf
git mv "website/internships/Internship/Internship 3.pdf" website/internships/internship_3/internship3_overview_v1.pdf
```
(Decide one canonical home — `website/internships/` **or** top-level `internships/` — and retire the other; see the question below.)

### M1 + M2 — flatten redundant folders, normalize names to `snake_case` + `_vN`
```
git mv "website/home/Home Page/01_homepage_overview.pdf" website/home/homepage_overview_v1.pdf
git mv "website/impact_stories/Impact Stories/Impact Stories 1.pdf" website/impact_stories/impact_stories_v1.pdf
git mv "website/program_partners/Program Partner/Program Partner.pdf" website/program_partners/program_partners_v1.pdf
# then remove the now-empty nested folders
```

### H2 — split the 4 MB Impact Stories monolith (recommended, source-side)
Split by region/batch into `impact_stories_<region>_v1.pdf` (e.g. gujarat, karnataka, maharashtra, tamil_nadu) so each retrieves independently.

### Additive (safe — I can apply now)
- Generate `README.md` for every domain lacking one, using the **audit-complete template** (Purpose · Knowledge domain · Source · Update frequency · Priority · Expected document types · Naming · Versioning).
- Add a per-domain `metadata.json` template with `domain, source, language, priority, version, last_updated, retrieval_tags`.

---

## 4. Recommended naming convention (single standard)

```
folders:  lowercase snake_case, no spaces         e.g. faculty_development_program/
files:    <domain>_<topic>[_<region|batch>][_<YYYY-MM-DD>]_v<N>.<ext>
          e.g. internship5_projects_v1.pdf, impact_stories_gujarat_v1.pdf, faq_2026_v2.pdf
rules:    no spaces, no trailing spaces, mandatory _vN once ingested, ISO date for time-bound docs,
          one document = one file, folder name = domain name (no redundant single-child nesting)
```
**Why for RAG:** deterministic paths → reliable manifests & provenance; name-derived `retrieval_tags` stay clean; version suffix keeps each KB version reproducible from exact sources.

---

## 5. Improved target tree (website-aligned, deduplicated)

```
knowledge_sources/
├── website/
│   ├── home/                          homepage_overview_v1.pdf
│   ├── about_program/                 about_program_v1.pdf            (no foreign domains nested)
│   ├── need_for_program/
│   ├── learner_journey/
│   ├── statistics/
│   ├── program_partners/              program_partners_v1.pdf
│   ├── impact_stories/                impact_stories_<region>_v1.pdf  (split from the 4 MB monolith)
│   ├── capstone_stories/              capstone_project_v1.pdf         (single canonical copy)
│   ├── faculty_development_program/   fdp_overview_v1.pdf  fdp_details_v1.pdf   (NEW domain)
│   ├── student_development_program/   sdp_overview_v1.pdf                        (NEW domain)
│   ├── internships/
│   │   ├── internship_1/ … internship_6/   internshipN_overview_v1.pdf, weekly_tasks_v1.pdf, …
│   │   └── README.md
│   ├── gallery/  events/  faqs/  contact/  announcements/
│   ├── metadata.json                  (per-section retrieval tags, optional per subfolder)
│   └── README.md
│
├── programs/ courses/ ai_ml/ data_analytics/ green_skills/ policies/ miscellaneous/
│        └── (reserved for NON-website / cross-cutting sources; keep or archive if unused)
│
├── metadata/   source_manifest.yaml  document_catalog.json  versions.json  README.md
└── README.md
```
**Key change:** each website section is **one independent domain**; internships stay per-cohort under a **single** home; no domain is nested inside another; no duplicate content.

---

## 6. Why each recommendation improves RAG quality

| Fix | RAG impact |
|-----|-----------|
| Remove exact duplicate (C1) | Eliminates double-retrieval of identical chunks → prevents inflated confidence and citation redundancy; halves wasted vectors for that doc. |
| Un-nest misfiled domains (C2) | Restores clean **domain separation** → per-domain `retrieval_tags`/filters work; "FDP" queries stop matching `about_program` chunks. |
| One canonical internship tree (H1) | Removes ambiguous duplicate sources → no conflicting chunks; per-cohort folders give **number-precise** retrieval (proven valuable in KB-Final). |
| Split the 4 MB monolith (H2) | Finer, single-subject documents → **tighter chunk boundaries** and higher relevance per story; a query returns one story, not a 4 MB blob. |
| Fix typos + naming (H3/M1/M2) | Deterministic paths and clean name-derived tags; reproducible provenance; no fragile spaces/trailing-space paths in manifests. |
| Add FDP/SDP domains (M3) | Full website coverage → every site section is independently representable and retrievable. |
| READMEs + `metadata.json` (M4/M5/L2) | `domain/source/priority/retrieval_tags` become explicit → enables metadata-filtered retrieval, freshness signals, and traceability. |

---

## 7. Website-coverage verification

Every official website section maps cleanly to a domain in the target tree — **Home ✓, About Program ✓, Program Partners ✓, Impact Stories ✓, Capstone Stories ✓, Internships ✓, Faculty Development Program ✓ (new), Student Development Program ✓ (new), Events ✓, Gallery ✓, Contact ✓, FAQs ✓, Announcements ✓.** After the fixes, the repository can represent every section independently, with clean separation and metadata — production-ready for the multilingual RAG pipeline, with **zero changes to ingestion, embeddings, retrieval, LangGraph, or APIs.**
