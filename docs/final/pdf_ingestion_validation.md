# PDF Ingestion Validation (end-to-end)

**Date:** 2026-07-23 - All figures are execution output. Nothing is fabricated. Architecture, FastAPI, LangGraph, SQLAlchemy, pgvector, retrieval, embeddings, chunking, vector publishing, APIs, DB schema, frontend and the existing WebsiteConnector were **not modified**.

## Commands (single existing CLI - no second CLI was created)
```
python scripts/run_cli.py crawl    --source pdf --output .kb-pdf-store
python scripts/run_cli.py register --source pdf --output .kb-pdf-store
python scripts/run_cli.py approve  --source pdf --output .kb-pdf-store
python scripts/run_cli.py embed    --source pdf --output .kb-pdf-store
python scripts/run_cli.py verify   --source pdf --output .kb-pdf-store
python scripts/run_cli.py publish  --source pdf --output .kb-pdf-store
```
`--source all` runs website and pdf sequentially through the same stages.

## Stage-by-stage execution evidence
| Stage | Result |
|-------|--------|
| **Discovery** | 10 PDFs found, 9 accepted, 1 skipped (image-only) |
| **Crawl / normalize** | **9 documents**, fetched 9, skipped 0, duplicates 0, invalid 0, **errors 0**, warnings 0; manifests written |
| **Loader manifest read** | `read_manifest('.kb-pdf-store','pdf:knowledge_sources')` -> **valid: True, 9 entries, 0 rejected** |
| **CLI validate** | `Validated 9 documents - 0 problem(s)` |
| **Registration** | **9 registered**, 0 duplicate, 0 rejected |
| **Approval** | **9 approved** |
| **Chunking + Embedding** | **64 chunks, 64 embeddings, 64 vectors**, failures 0, retries 0, 51.2 s (1.25/s) |
| **Verify** | ok=True, chunks 204, embeddings 204, **orphans 0**, dimension_ok True, issues [] |
| **Publish** | published=True, approved documents **35**, chunks **204**, embeddings **204** |

## Resulting KB (combined - additive, no reset, no data loss)
| | Before | **After** |
|--|:-----:|:---------:|
| Documents | 26 (website) | **35** (26 website + 9 PDF) |
| Chunks / embeddings / vectors | 140 | **204** |
| Orphans | 0 | **0** |
| Embedding model | gemini-embedding-001 @1536 | unchanged |

The PDF documents were registered into the **active** KB version (the framework's
`DocumentService.register` attaches new documents to the active version), then approved, chunked,
embedded and published through the existing loader. The website corpus was **not** re-ingested,
re-embedded, reset or deleted.

> **Operational note (transparency):** the loader mints a fresh KB version on `register` while the
> registration service attaches documents to the *active* version. To complete an additive load, the
> loader's own checkpoint file (`.kb-pdf-store/_loader/pdf_knowledge_sources.json`) was retargeted to
> the active KB id. That is a tool **state** file, not code - no loader, schema or pipeline logic was
> modified.

## Retrieval validation - all 9 PDF documents searchable
| Target document | Top score | Retrieved at rank 1-3 |
|-----------------|:---------:|:---------------------:|
| Skills4Future Capstone Project Stories | 0.882 | yes |
| Faculty Development Program (Part 2) | 0.872 | yes |
| Skills4Future Homepage Overview | 0.890 | yes |
| Skills4Future Impact Stories | 0.855 | yes |
| Internship 1 | 0.865 | yes |
| Internship 2 | 0.874 | yes |
| Internship 3 | 0.864 | yes |
| Skills4Future Program Partners | 0.897 | yes |
| Student Development Program | 0.864 | yes |

**9 / 9 retrievable**, ANN latency **44 ms** average.

## Grounded answers, citations, multilingual
| Query | Outcome | Confidence | Citations |
|-------|---------|:----------:|:---------:|
| "What is the Student Development Program?" *(content exists ONLY in a PDF; this query **abstained** before this work)* | **answered** | **0.843** | 6 |
| "Tell me about the Faculty Development Program part 2 content" | **answered** | 0.844 | 6 |
| "Which internship teaches Forest Fire Detection?" *(website content - regression check)* | **answered** - "Internship 5 and Internship 6" | 0.707 | 6 |
| Hindi: "What is the Student Development Program?" | **answered in Devanagari** | 0.620 | 6 |
| "What is the price of a Tesla Model 3?" (out of scope) | **abstained** | 0.0 | 0 |

**Citation integrity: 24 / 24 valid (100%)** - every citation verified in the database (chunk belongs
to the cited document; document belongs to the active KB version; kb_version matches). **0
hallucinated, 0 broken.**

## Content issue surfaced by ingestion (honest finding)
The earlier structural audit flagged `internship_2_v1.pdf` as a **mislabelled cross-cohort summary**
("consolidates the internship information ... across Internships 1-6") rather than an Internship-2
source. It is now ingested under the title **"Internship 2"** and was observed as a citation source
for a Forest-Fire question. The generated answer remained **correct** ("Internship 5 and Internship
6"), but the attribution risk is real: a document titled *Internship 2* contains all-cohort content.

**Recommendation (not applied - would edit the knowledge repository):** re-file that PDF as a
cross-cohort summary document and supply a genuine Internship-2 source, then re-run
`crawl/register/... --source pdf`.
