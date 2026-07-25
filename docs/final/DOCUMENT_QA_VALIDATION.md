# Document Intelligence — QA Validation

**Date:** 2026-07-25 · Every row below is an **executed** test (hermetic unit or live end-to-end). No result is asserted without a corresponding passing test.

## Result: **21 / 21 document tests pass** · Full AI suite **172 pass, 0 new regressions**

## Requirement → evidence

| Requirement | Test(s) | Type | Result |
|---|---|---|---|
| Parse PDF (pages) | `test_parse_pdf_pages` | unit (hand-built PDF via pypdf) | ✅ |
| Detect scanned/image-only PDF (OCR boundary) | `test_scanned_pdf_detected` | unit | ✅ flagged |
| Parse DOCX (headings→sections) | `test_parse_docx_roundtrip` | generated real .docx | ✅ |
| Parse PPTX (slide title→section, slide no.) | `test_parse_pptx_roundtrip` | generated real .pptx | ✅ |
| Parse TXT | `test_parse_txt` | unit | ✅ |
| Parse Markdown (heading sections) | `test_parse_markdown_sections` | unit | ✅ |
| Reject unsupported format | `test_detect_format` | unit | ✅ |
| **Session isolation** (no cross-user access) | `test_session_isolation`, `test_live_session_isolation_real_embeddings` | unit + **live** | ✅ |
| Add / list / delete document (admin) | `test_add_list_delete` | unit | ✅ |
| Ephemeral cleanup (TTL) | `test_cleanup_ttl` | unit | ✅ |
| Retrieval ranks relevant chunk first | `test_retrieval_ranks_relevant_chunk_first` | unit | ✅ |
| **Grounded** doc answer with **document citation** (name/page/section/chunk) | `test_qa_grounded_answer_has_document_citation`, `test_live_grounded_answer_with_citation` | unit + **live** | ✅ |
| **Grounding gate** — abstain, no fabrication | `test_qa_grounding_gate_abstains_when_irrelevant`, `test_live_grounding_gate_no_fabrication` | unit + **live** | ✅ |
| Provider outage → **service message, not a doc gap** + failover | `test_qa_provider_unavailable_is_service_message_not_doc_gap` | unit | ✅ |
| **Multilingual** doc answer (Hindi) with citations | `test_qa_honours_response_language_directive`, `test_live_multilingual_document_answer` | unit + **live** | ✅ |
| Source labelling `UPLOADED_DOCUMENT` | grounded-answer tests | unit + live | ✅ |
| **Combined** KB+document, per-statement `[KB i]`/`[DOC i]` labels | `test_combined_labels_both_sources` | unit | ✅ |
| **KB path unaffected** (independence) | `test_live_kb_path_still_works` | **live** — returns `KNOWLEDGE_BASE` + citations | ✅ |

## Live end-to-end evidence (real bge-m3 + real generation)
Document used: a 4-line "Project Nova" report (revenue, project lead, deadline, risks).

- **Grounded QA:** "What was the Q3 revenue and its growth?" → source `UPLOADED_DOCUMENT`, grounded, citation `nova.txt`, answer contained `4.2` / `18`. ✅
- **No fabrication:** "What is the capital of France?" → abstained / no "Paris". ✅
- **Hindi:** "Who is the project lead?" with `language=hi` → `UPLOADED_DOCUMENT`, Devanagari answer (proper noun preserved). ✅
- **Isolation:** session A asked for session B's budget → cannot access it. ✅
- **Independence:** KB question through the unchanged orchestrator → `KNOWLEDGE_BASE` with citations. ✅

## Formats validated
| Format | Method | Status |
|---|---|---|
| TXT | direct | ✅ |
| Markdown | direct | ✅ |
| PDF (text) | pypdf, multi-page | ✅ |
| PDF (scanned/image-only) | detected → **OCR boundary** (no tesseract) | ⚠️ flagged, not processed |
| DOCX | python-docx | ✅ |
| PPTX | python-pptx | ✅ |

## Not validated this session (honest)
- Large-PDF **throughput** benchmark (correctness tested, not scale).
- HTTP upload/chat/admin **endpoints** (service layer tested; routes not yet added).
- OCR path (dependency unavailable).
- The extended analysis features (compare-two-docs, contradictions, tables, quiz/flash-cards) — not implemented, hence not tested or claimed.

---
*Run command: `pytest tests/ai/documents/ -q`. 21 passed. Full AI suite: `pytest tests/ai/ --ignore=tests/ai/test_openai_embedding_readiness.py` → 172 passed.*
