# PDF Connector Validation

**Date:** 2026-07-23 - All figures are execution output. Nothing is fabricated. Architecture, FastAPI, LangGraph, SQLAlchemy, pgvector, retrieval, embeddings, chunking, vector publishing, APIs, DB schema, frontend and the existing WebsiteConnector were **not modified**.

## Design: extension, not a second architecture

`PdfConnector` subclasses the same `Connector` base as `WebsiteConnector` and implements **only** the
four source-specific stages. Everything else is inherited, so there is exactly one implementation of
each downstream concern:

| Stage | Implementation |
|-------|----------------|
| `discover` / `crawl` / `download` / `extract` | **PdfConnector** (new, source-specific) |
| `normalize` (`to_markdown`) | **inherited** - shared normalizer |
| `clean` (`clean_markdown`) | **inherited** |
| `metadata` (`infer_metadata`) | **inherited** |
| `checksum` / `validate` / `build_document` / `save` | **inherited** |
| Registration / chunking / embedding / vector publish | **existing loader, unchanged** |

Extraction output is mapped onto the **shared `ContentBlock` model** (`PARAGRAPH`, `LIST`, `TABLE`),
so the existing normalizer renders PDF content exactly as it renders website content. No parallel
normalization, chunking or registration code exists.

## Supported features
| Capability | Status |
|------------|:------:|
| Text PDFs | supported |
| Multi-page documents | supported (up to 26 pages observed) |
| UTF-8 text | supported |
| Tables where possible | supported - conservative column heuristic emits `BlockType.TABLE`; falls back to paragraphs rather than inventing structure |

## Defect detection (report only - never OCR, never repair)
| Condition | Detection | Result in this repository |
|-----------|-----------|---------------------------|
| Encrypted | `PdfReader.is_encrypted` | 0 found |
| Corrupted | any parse/extract exception | 0 found |
| Empty | 0 pages, or 0 extractable characters | 0 found |
| Scanned / image-only | `< 40 chars per page` average | **1 found** (`faculty_development_program_1_v1.pdf`) |
| Duplicate | file **SHA256** equality | 0 found (repository was de-duplicated earlier) |
| Unsupported file types | extension filter | ignored silently (not knowledge sources) |

## Per-document validation facts (execution output)
| Document | Pages | Extracted chars | manifest | metadata | Inconsistencies |
|----------|:----:|:---------------:|:--------:|:--------:|:---------------:|
| capstone_stories/capstone_project_v1.pdf | 6 | 2420 | ok | ok | **0** |
| faculty_development_program_2_v1.pdf | 3 | 2391 | ok | ok | **0** |
| home/home_page_overview_v1.pdf | 4 | 1820 | ok | ok | **0** |
| impact_stories/impact_stories_v1.pdf | 14 | 2706 | ok | ok | **0** |
| internships/internship_1/internship_1_v1.pdf | 26 | 30343 | ok | ok | **0** |
| internships/internship_2/internship_2_v1.pdf | 2 | 2701 | ok | ok | **0** |
| internships/internship_3/internship_3_v1.pdf | 4 | 5740 | ok | ok | **0** |
| program_partners/program_partners_v1.pdf | 2 | 2095 | ok | ok | **0** |
| student_development_program_v1.pdf | 5 | 1611 | ok | ok | **0** |

Validation performed: **page count, extracted text length, document SHA256, metadata consistency,
manifest consistency, duplicate detection** - all six required checks.

## Shared-pipeline validation
All 9 documents passed the **existing** `validate()` stage: `ValidationResult(valid=True, errors=[])`.
Categories were assigned by the **inherited** `infer_metadata` (program x8, about x1).

## Regression: WebsiteConnector unchanged
`app/ingestion/connectors/website/connector.py` was **not modified**. Live proof:
```
python scripts/run_cli.py dry-run --max-pages 3
== source: website (website:skills4future.in) ==
documents: 3, fetched: 3, errors: 0, invalid: 0
```
`--source` defaults to `website`, so every existing command behaves exactly as before.

## Files changed (3 only)
| File | Change |
|------|--------|
| `app/ingestion/connectors/pdf/__init__.py` | placeholder -> real implementation (the declared extension point) |
| `app/ingestion/cli/main.py` | **extended** existing CLI with `--source {website,pdf,all}` and `--input`; website remains the default |
| `pyproject.toml` | added opt-in extra `ingestion-pdf = ["pypdf==6.14.2"]` |
