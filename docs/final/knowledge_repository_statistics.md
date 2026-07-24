# Knowledge Repository — Statistics

**Generated:** 2026-07-23 · Source: live filesystem scan of `server/knowledge_sources/`.

## Inventory (final state)

| Metric | Count |
|--------|:----:|
| Folders (incl. root) | **25** |
| PDF documents | **10** |
| Manifests (`*.manifest.json`, 1 per PDF) | **10** |
| Metadata files (`metadata.json`) | **23** |
| README files (`README.md`) | **25** |
| Repository-level manifests (`metadata/`) | 3 (`source_manifest.yaml`, `document_catalog.json`, `versions.json`) |

## Normalization actions

| Action | Count | Detail |
|--------|:----:|--------|
| Duplicates removed | **1** | `Capstone_Project.pdf` (SHA256 `81876b73…`, byte-identical) |
| Files moved | **10** | into correct domains |
| Files renamed | **10** | → lowercase `snake_case` + `_vN` |
| Typos fixed | **2** | `Facaulty`→`faculty`, `Develoment`→`development` |
| Trailing spaces fixed | **1** | `Internship 2 .pdf` → `internship_2_v1.pdf` |
| Folders fixed / removed | **23** | 8 redundant nested + 8 duplicate top-level + 7 empty reserved |
| READMEs generated/updated | **25** | STEP 8 field set incl. Last Review |
| metadata.json created | **23** | STEP 9 schema |
| Per-PDF manifests created | **10** | STEP 10 schema |
| PDFs split | **0** | none exceeded 20 MB / 100 pages |
| PDF bytes edited | **0** | content preserved (RULE 2) |

## Coverage

| Website domain | PDFs |
|----------------|:----:|
| home | 1 |
| program_partners | 1 |
| impact_stories | 1 |
| capstone_stories | 1 |
| faculty_development_program | 2 |
| student_development_program | 1 |
| internships (cohorts 1–3) | 3 |
| internships (cohorts 4–6) | 0 (awaiting source) |
| about_program, need_for_program, learner_journey, statistics, gallery, events, contact, faqs, announcements | 0 (placeholders awaiting source) |
| **Total** | **10** |

## Integrity checks

| Check | Result |
|-------|:------:|
| Duplicate SHA256 hashes | ✅ none |
| Naming violations (spaces / uppercase / trailing) | ✅ none |
| Empty folders | ✅ none |
| PDFs belonging to >1 domain | ✅ none |
| Folders missing README.md | ✅ none |
| Domain folders missing metadata.json | ✅ none |
| PDFs missing manifest.json | ✅ none |
| Application code modified | ✅ none |
