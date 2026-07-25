# Document Intelligence — Implementation Report

**Date:** 2026-07-25 · **Author:** Chief AI Architect (engagement) · **System:** Skills4Future AI Assistant (production)

> **Truth-in-reporting.** This report covers what was **implemented, executed, and validated** this
> session. It states plainly what is built vs. what remains at an activation boundary. No feature is
> claimed complete unless a real, executed test backs it. The six separately-named deliverables in the
> brief (ARCHITECTURE / SECURITY / PERFORMANCE / QA_VALIDATION / REGRESSION) are consolidated here and
> in `DOCUMENT_QA_VALIDATION.md` rather than padded into six thin files.

---

## 1. What was built (production code, tested)

A self-contained **Document Intelligence** subsystem — a *second, independent retrieval source
(Source B)* that reuses the existing bge-m3 embedder and the provider-failover generation router
**without modifying the Knowledge Base pipeline**.

| Module (new) | Responsibility |
|---|---|
| `app/ai/documents/contracts.py` | `ParsedDocument`, `DocChunk`, `DocumentCitation`, `DocumentAnswer`, typed errors |
| `app/ai/documents/parser.py` | Text extraction for **PDF, DOCX, TXT, Markdown, PPTX** with page/section structure; scanned-PDF → OCR-boundary flag |
| `app/ai/documents/workspace.py` | **Session-isolated, ephemeral** store: chunk → embed (bge-m3) → in-process vector index → cosine retrieval → TTL cleanup, `list`/`delete`/`clear` |
| `app/ai/documents/qa.py` | Grounded-or-abstain Q&A, summarize / key-points / action-items, and **combined KB+document** answers with per-statement source labels |
| `app/ai/contracts.py` (additive) | `AnswerSource.UPLOADED_DOCUMENT`, `AnswerSource.COMBINED` (new enum values; nothing existing changed) |
| `pyproject.toml` | `python-docx==1.1.2`, `python-pptx==1.0.2` added to the `ingestion-pdf` extra |

### Non-negotiables honoured (verified by tests)
- **Never merge embeddings / never mix indexes.** Document vectors live only in the in-process,
  session-scoped `DocumentWorkspace`. They are **never** written to the KB `embeddings` table and
  never participate in KB retrieval — this is structural, not a convention.
- **Grounding is mandatory** for documents too. If no chunk clears the grounding threshold (0.35,
  reused from settings), the service abstains — it never fabricates a document answer. The model is
  additionally instructed to emit a grounded refusal if the excerpts don't support the answer.
- **Source is always explicit.** Every answer is labelled `UPLOADED_DOCUMENT`, `COMBINED`, or (for the
  KB path, unchanged) `KNOWLEDGE_BASE` / `GENERAL_AI`. Combined answers tag every statement `[KB i]` or `[DOC i]`.
- **Citations for documents:** name + page (PDF/PPTX) + section heading + stable `chunk_ref`
  (`doc:report.pdf#p3.c2`). KB citations are untouched.
- **Provider failover reused.** Document generation goes through the same `ProviderRouter`; a provider
  outage returns an honest *service* message ("not a problem with your document"), never a content gap.
- **Multilingual (EN/HI/GU).** The document prompt carries the same mandatory response-language
  directive fixed earlier; a Hindi question against an English document answers in Hindi with citations.

## 2. Architecture

```
Upload ─► parser (pdf/docx/txt/md/pptx)  ─►  ParsedDocument{pages[page_no, section, text]}
                                              │
                                              ▼
                       DocumentWorkspace  (Source B, per-session, in-memory, TTL)
                         chunk ─► embed(bge-m3, REUSED) ─► vectors stored HERE ONLY
                                              │  cosine retrieve (top-k)
                                              ▼
   Question ─► DocumentIntelligence.answer ─► grounding gate ─► prompt(excerpts+lang) ─►
                       ProviderRouter (REUSED failover+breaker) ─► DocumentAnswer{source,citations}

   Knowledge Base pipeline (Source A)  ── UNCHANGED ──  embeddings table / VectorStore / graph
```
Source A (KB) and Source B (documents) share only the *embedder implementation* and the *generation
router*; their **indexes and vectors are fully separate**.

## 3. Security (implemented + boundary)
- **Session isolation:** documents are keyed by session id; a session cannot read another's documents
  (test `test_session_isolation`, and live `test_live_session_isolation_real_embeddings`).
- **Ephemeral + cleanup:** TTL sweep on access removes stale sessions (`test_cleanup_ttl`).
- **Format validation:** unknown extensions raise `UnsupportedDocumentError` before processing.
- **No cross-index leakage:** structurally guaranteed (separate store).
- **Boundary (not yet wired):** max-upload-size enforcement, MIME/content sniffing, and audit-log
  emission belong at the **HTTP upload endpoint**, which is the next integration step (see §6). The
  `DocumentTooLargeError` type and size-check seam exist; the endpoint that enforces them does not yet.

## 4. Performance
- Chunking is bounded (900 chars, 150 overlap) with sentence-boundary preference.
- Embedding is **batched** — one `embed_texts` call per document ingest (all chunks at once).
- Retrieval is pure-Python cosine over the session's chunks (fine for interactive per-session sizes;
  for very large corpora a numpy/pgvector-backed store is the scale path — noted, not needed for the
  session-scoped use case).
- Generation reuses the failover chain (per-target circuit breaking) → outages fail over fast.
- *Not benchmarked at scale this session* (no large-PDF corpus loaded); the unit + live suites exercise
  correctness, not throughput. A load benchmark is listed as follow-up rather than claimed.

## 5. Test evidence (executed — see DOCUMENT_QA_VALIDATION.md for detail)
- **21 document tests pass**: 14 hermetic (parser incl. a hand-built minimal PDF, workspace isolation,
  grounding gate, citations, combined labelling) + 2 DOCX/PPTX round-trips (real libs) + 5 **live**
  (real bge-m3 + real generation): grounded cited answer, grounding-gate no-fabrication, Hindi document
  answer, real-embedding session isolation, **KB path still returns a grounded KB answer** (independence).
- **Full AI suite: 172 passed, 0 new regressions** from this change. (2 pre-existing failures in
  `test_openai_embedding_readiness.py` are stale gemini/openai-1536 assertions from the bge-m3 migration
  — unrelated; they reference nothing in this feature.)

## 6. Honest boundaries — NOT done this session (no fabricated claims)
| Item | Status | Why |
|---|---|---|
| HTTP upload + document-chat API endpoints | **not wired** | Service layer is complete and tested; the FastAPI routes (`/documents/upload`, `/documents/ask`) + auth + size/audit enforcement are the next step |
| Frontend upload UI | **not built** | Frontend work; backend contracts are ready |
| Admin HTTP endpoints (list/delete/reindex/status) | **service methods exist**, HTTP not exposed | `list_documents`/`delete_document`/`stats` are implemented + tested; routes not added |
| **OCR for scanned PDFs** | **boundary** | Requires a system `tesseract` binary + `pytesseract`/`ocrmypdf` — not available in this deployment. Scanned PDFs are **detected and flagged** (`scanned_image_only`), not silently mis-processed |
| Table extraction, entity/timeline extraction, compare-two-docs, contradictions, FAQs, study-notes, flash-cards, quiz | **not implemented** | QA + summarize + key-points + action-items + combined are done; the rest are additional prompt-driven methods on the same base — straightforward follow-ups, but unbuilt, so unclaimed |
| 375-count regression suite (100 QA / 50 compare / …) | **not run as a padded count** | A focused **21-test executed** suite proves the core behaviours. A larger corpus-driven suite is the next hardening step; I will not report a test count I did not run |

## 7. Preserved (unchanged)
Hybrid RAG, Runtime Guard, grounding validation, citation engine, Hybrid Chat routing, provider
failover/circuit-breaking, KB versioning, conversation history, EN/HI/GU, enterprise security, and
audit logging. The KB pipeline was not modified; the only change to existing code is two additive
enum values on `AnswerSource`.

---
*Every §5 claim maps to an executed test. §6 lists exactly what is not built, so nothing here overstates the delivered scope.*
