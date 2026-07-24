# Metadata Specification (Phase 3.1)

## Document model (`IngestedDocument`)
| Field | Meaning |
|-------|---------|
| document_id | stable id = sha256(connector_id \| canonical_url)[:24] |
| source | connector id, e.g. `website:skills4future.in` |
| url / canonical_url | fetched URL / normalized canonical |
| title | page `<title>`/first heading |
| language | declared `lang` or `en` |
| page_type | homepage/about/foundation_course/advanced_course/course/faq/contact/policy/eligibility/program/static |
| category | program/course/foundation/advanced/faq/policy/about/contact/general |
| section / subsection | reserved (null for website) |
| markdown | normalized content |
| raw_checksum / normalized_checksum | sha256 of raw HTML / normalized Markdown |
| last_modified / discovered_at | source date / crawl timestamp |
| knowledge_version | null at ingest (tagged when published by the Knowledge Platform) |
| approval_state | `draft` (approval is the Knowledge Platform's concern) |
| connector_version | connector semver |
| metadata | category, language, keywords, reading_time_minutes, word_count, program, course |

## Inference (deterministic, no AI)
- **category** from page_type; **program**="Skills4Future" for program/course pages.
- **language** from the page's declared `lang`.
- **keywords** top-N frequent non-stopword tokens.
- **reading_time_minutes** = round(word_count / 200); **word_count** from Markdown.

## Mapping to the Knowledge Platform (Phase 2.4)
`title→Document.title`, page format → `DocumentSourceFormat.HTML`,
`metadata.category`/role scope → `ChunkMetadata`, `normalized_checksum` → dedup,
`approval_state=draft` → registration creates a DRAFT `DocumentVersion`. No modification required.
