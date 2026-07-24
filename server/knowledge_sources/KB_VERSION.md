# Knowledge Base Version

| Field | Value |
|-------|-------|
| **Knowledge Base Version** | `KB-SOURCES-1.0` (source repository) |
| **Date** | 2026-07-23 |
| **Documents** | 10 PDFs across 9 domains |
| **Embedding Model** | `gemini-embedding-001` (1536-dim, cosine) |
| **Chunk Strategy** | fixed-size — size 1000 chars, overlap 150 (frozen pipeline default) |
| **Source** | https://skills4future.in (official website) |
| **Status** | **Source repository: VALIDATED.** Not yet ingested — the PDF ingestion connector is a declared placeholder (see `docs/final/ingestion_validation.md`). |

## Currently ACTIVE retrieval KB (separate, website-derived)

| Field | Value |
|-------|-------|
| Active KB version | `a539ac6e-5a5a-4784-99ab-f0e368853b9d` (version_number 1, "KB Final") |
| Documents / chunks / vectors | 26 / 140 / 140 |
| Embedding model | `gemini:gemini-embedding-001` @ 1536 |
| Vector index | pgvector HNSW (cosine, m=16, ef_construction=64) |
| Built from | website crawl of skills4future.in (NOT the PDFs in this repository) |
| Status | **LIVE and serving** |

> The PDF repository and the live retrieval KB are currently two separate corpora. Ingesting the
> PDFs requires the PDF connector to be implemented — no code was written for it in this task.

## Documents

| ID | Domain | Version | Priority | Size |
|----|--------|---------|----------|------|
| `capstone_project` | website/capstone_stories | 1.0 | medium | 1528 KB |
| `fdp_1` | website/faculty_development_program | 1.0 | high | 217 KB |
| `fdp_2` | website/faculty_development_program | 1.0 | high | 578 KB |
| `home_page_overview` | website/home | 1.0 | high | 1138 KB |
| `impact_stories` | website/impact_stories | 1.0 | high | 4059 KB |
| `internship_1` | website/internships/internship_1 | 1.0 | high | 504 KB |
| `internship_2` | website/internships/internship_2 | 1.0 | high | 24 KB |
| `internship_3` | website/internships/internship_3 | 1.0 | high | 717 KB |
| `program_partners` | website/program_partners | 1.0 | medium | 359 KB |
| `sdp` | website/student_development_program | 1.0 | high | 500 KB |
