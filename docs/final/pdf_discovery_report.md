# PDF Discovery Report

**Date:** 2026-07-23 - All figures are execution output. Nothing is fabricated. Architecture, FastAPI, LangGraph, SQLAlchemy, pgvector, retrieval, embeddings, chunking, vector publishing, APIs, DB schema, frontend and the existing WebsiteConnector were **not modified**.

## Command
```
python scripts/run_cli.py crawl --source pdf --output .kb-pdf-store
```

## Discovery: recursive, no hardcoded folders
`PdfConnector.discover()` walks `knowledge_sources/` with `rglob("*")`, accepting only `*.pdf`.
Folder names are never hardcoded - any new domain folder is picked up automatically.

| Metric | Value |
|--------|:----:|
| PDFs discovered (recursive) | **10** |
| Accepted for ingestion | **9** |
| Skipped and reported | **1** |
| Non-PDF files considered | ignored by extension (README.md, metadata.json, manifest.json, index.json) |

## Domains discovered automatically
| Domain (folder) | PDFs | PageType assigned |
|-----------------|:----:|-------------------|
| `website/home` | 1 | homepage |
| `website/about_program` | 0 | - |
| `website/program_partners` | 1 | about |
| `website/impact_stories` | 1 | program |
| `website/capstone_stories` | 1 | program |
| `website/faculty_development_program` | 2 (1 skipped) | program |
| `website/student_development_program` | 1 | program |
| `website/internships/internship_1` | 1 | program |
| `website/internships/internship_2` | 1 | program |
| `website/internships/internship_3` | 1 | program |

## Skipped document (reported, never repaired, never OCR'd)
| Document | Reason | Detail |
|----------|--------|--------|
| `website/faculty_development_program/faculty_development_program_1_v1.pdf` | **image_only** | 4 pages, **0 extractable characters** - the file is image/scan based |

Per the rules the connector **does not OCR and does not repair**. The document is excluded from
ingestion and surfaced in the report so an owner can supply a text-bearing version.

## Sidecar association
Every accepted PDF was associated with:
- its per-file `<stem>.manifest.json` (title, version, document_type, language, priority, source, topics)
- its folder `metadata.json` (domain, language, priority, source, version, last_updated, retrieval_tags)

**Sidecar consistency failures: 0** across all 9 accepted documents.
