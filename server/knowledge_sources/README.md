# Skills4Future — Knowledge Source Repository

**Location:** `server/knowledge_sources/`

The single, canonical home for **ORIGINAL** source documents feeding the Skills4Future enterprise
RAG platform. Every Knowledge Base version is reproducible from the documents stored here.

> ### Hard boundary
> - Nothing here is normalized, cleaned, chunked, embedded, or indexed.
> - **No generated artifacts are ever saved here** (no chunks, embeddings, vectors).
> - This repository never modifies ingestion, PostgreSQL, pgvector, embeddings, chunking, loaders,
>   parsers, prompts, or any API. It is source files + documentation only.

## Enterprise knowledge lifecycle

```
Original Documents -> knowledge_sources/ -> Ingestion Pipeline -> Normalization -> Cleaning ->
Metadata Extraction -> Chunking -> Embedding -> Vector Database -> Knowledge Version ->
Enterprise RAG -> User Chat
```
Everything from **Ingestion Pipeline** onward is the frozen platform's domain. This repository owns
only the pristine originals (the first box).

## Structure

```
knowledge_sources/
├── website/                 canonical source tree, one folder per website domain
│   ├── home/                about_program/  need_for_program/  learner_journey/  statistics/
│   ├── program_partners/    impact_stories/ capstone_stories/
│   ├── faculty_development_program/  student_development_program/
│   ├── internships/         internship_1/ … internship_6/
│   ├── gallery/  events/  contact/  faqs/  announcements/
│   ├── metadata.json
│   └── README.md
├── metadata/                repository-level manifests (source_manifest.yaml, document_catalog.json, versions.json)
└── README.md
```

Every domain folder contains `README.md` + `metadata.json`; every PDF has a sibling
`<name>.manifest.json`.

## Conventions

- **Immutable originals** — never overwrite an ingested file; add `_v(N+1)` and retain the old.
- **Naming** — lowercase `snake_case`, no spaces, `_vN` version suffix, ISO date for time-bound docs.
- **One document = one file;** folder name = domain name (no redundant nesting).
- **One PDF = exactly one domain** (no cross-domain duplication).
- **Only official, grounded content** from skills4future.in — never fabricated or inferred.

## Future scalability

New categories are added by creating a folder + `README.md` + `metadata.json` — the ingestion
architecture is category-agnostic and needs **no code changes**. Examples: `research/`, `partners/`,
`certifications/`, `placement/`, `government_schemes/`, `blogs/`, `news/`.
