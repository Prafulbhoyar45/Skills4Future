# PHASE A - Knowledge Source Validation

**Date:** 2026-07-23 - Evidence-based; no test result is fabricated. Architecture, APIs, LangGraph, FastAPI, SQLAlchemy, pgvector schema, embeddings, chunking, prompts and frontend were **not modified**.

## Result: **PASS**

| Check | Result |
|-------|--------|
| PDFs present | **10 / 10** |
| Per-PDF `manifest.json` | **10 / 10** present, all valid JSON |
| Folder `metadata.json` | **23 / 23** present, all valid JSON (0 parse errors) |
| `README.md` coverage | **25 / 25** folders |
| Orphan manifests (manifest without PDF) | **0** |
| Duplicate PDF filenames across domains | **0** |
| Every document in exactly one domain | yes |

### Inventory
| Document | Domain | Size |
|----------|--------|------|
| capstone_project_v1.pdf | capstone_stories | 1528 KB |
| faculty_development_program_1_v1.pdf | faculty_development_program | 217 KB |
| faculty_development_program_2_v1.pdf | faculty_development_program | 578 KB |
| home_page_overview_v1.pdf | home | 1138 KB |
| impact_stories_v1.pdf | impact_stories | 4059 KB |
| internship_1_v1.pdf | internships/internship_1 | 504 KB |
| internship_2_v1.pdf | internships/internship_2 | 24 KB |
| internship_3_v1.pdf | internships/internship_3 | 717 KB |
| program_partners_v1.pdf | program_partners | 359 KB |
| student_development_program_v1.pdf | student_development_program | 500 KB |

---

# PHASE J - Internship PDF Audit (report only, **no repair performed**)

Text extracted with `pypdf`, installed to the *system* Python for audit only - the application venv
was **not** modified. No OCR, no PDF regeneration, no content edits.

| Document | Pages | Size | Extracted words | Encrypted | Topic coverage |
|----------|:----:|:----:|:---------------:|:---------:|----------------|
| internship_1_v1.pdf | **26** | 504 KB | **4057** | no | 5/5 (weekly, timeline, eligibility, submission, projects) |
| internship_2_v1.pdf | **2** | 24 KB | **345** | no | keywords present but very shallow |
| internship_3_v1.pdf | **4** | 717 KB | **783** | no | 4/5 - **submission: 0 matches** |

### CRITICAL - `internship_2_v1.pdf` is NOT an Internship-2 document
Its extracted opening text reads:

> *"Skills4Future Internship Knowledge Base (Compiled) - This PDF consolidates the internship
> information you provided **across Internships 1-6**. It includes the recurring structure used b..."*

It is a **2-page cross-cohort summary of Internships 1-6**, not a source document for Internship 2.
Filed under `internships/internship_2/`, it **violates one-document-one-domain in content terms** and
would inject cohort-2-labelled chunks that describe all six cohorts - a genuine retrieval-precision
and attribution risk.

### HIGH - `internship_3_v1.pdf` is a website page capture and lacks submission content
Extracted text begins with site navigation (*"Home / Internship / Internship 2024-25 Internship
2025-26 | Internship 2 Internship 3 ..."*), indicating a rendered page capture including nav chrome.
It contains **no submission content** (0 keyword matches) versus 24 matches in Internship 1.

### PASS - `internship_1_v1.pdf` is complete
26 pages, 4057 words, all five topics well represented (projects 66, timeline 41, weekly 25,
submission 24 keyword matches).

**Per instruction nothing was repaired.** Owner decisions recommended: re-file `internship_2_v1.pdf`
as a cross-cohort summary and supply a genuine Internship-2 source; supply Internship-3 submission
content; supply cohorts 4-6.
