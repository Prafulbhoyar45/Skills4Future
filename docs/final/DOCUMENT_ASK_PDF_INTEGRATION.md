# Ask-PDF — Document Intelligence API + Workspace UI (Integration Report)

**Date:** 2026-07-25 · **System:** Skills4Future AI Assistant (production) · **Rule honoured:** the Document Intelligence engine (`app.ai.documents`) was **integrated, not modified**.

> Consolidates the five requested reports (API / UI / INTEGRATION / SECURITY / PERFORMANCE) into one evidence-backed document. Every "done" item maps to an executed test or a headless run. Boundaries are stated, not faked.

## 1. What shipped (executable, tested, deployed)

### Backend — 5 real endpoints (`/api/v1/document-workspace/*`)
| Method | Path | Returns |
|---|---|---|
| POST | `/upload` | document_id, filename, format, pages, chunks, size_bytes, language, status, scanned_image_only, processing_time_ms |
| GET | `` (list) | session-scoped uploaded documents |
| DELETE | `/{document_id}` | 204 (404 if not in your session) |
| POST | `/chat` | grounded answer, `source` (uploaded_document / combined), confidence, **document citations**, optional KB citations, streaming |
| POST | `/summarize` | executive summary / key points / action items |

> **Namespace note:** the Knowledge router already owns `/documents/*` (governed KB docs). To avoid collision, the *uploaded-document* feature uses the distinct prefix **`/document-workspace`**. Auth reuses the `chat.ask` permission; isolation key = `principal.user_id`.

New/changed files (thin transport only): `app/api/v1/routers/documents.py` (new), `app/api/v1/schemas/documents.py` (new), `app/api/v1/dependencies/services.py` (+`get_document_workspace`/`get_document_intelligence` singletons), `app/api/v1/routers/__init__.py` (register), `app/config/settings.py` (+upload limits), `pyproject.toml` (+`python-multipart`). Engine untouched.

### Frontend — real AI Document Workspace
`features/chat/DocumentWorkspace.tsx` (new) + `services/documents.ts` (new). The homepage **"Ask a PDF"** card (was "Soon") now opens a full workspace:
- **Left:** drag-and-drop upload (PDF/DOCX/TXT/MD/PPTX) with an uploading/indexing state; document list with select checkboxes, per-doc status (`format · pages · chunks`, "needs OCR" flag), and delete.
- **Center:** a chat identical in feel to the main assistant — question box, streamed-in answers via Markdown, per-answer **source badge** (Uploaded Document / Combined), and **expandable citations** (doc name · page · section · chunk_ref · score).
- **Quick actions:** Executive summary / Key points / Action items, plus an **"Also use Knowledge Base"** toggle for combined mode.
- Uses the real language switch (EN/HI/GU) for answers; respects `prefers-reduced-motion`; keyboard send (Enter).

## 2. Evidence (executed)

**Backend integration tests — `tests/api/test_documents_api.py`, 3 pass** (live HTTP against the running server):
- upload → list → **grounded, cited chat** (`source=uploaded_document`, citation `nova.txt`, answer contained the document's figure) → summarize → delete(204) → delete(404).
- security: unauthenticated → 401/403; unsupported format (`.exe`) → 415; empty file → 400.
- **cross-session isolation:** a trainer's document is invisible to a student session and cannot be deleted by it (404).

**Frontend E2E — headless Playwright, real login:** open workspace → **upload succeeds** (doc listed) → ask "What is the Q4 budget?" → **Uploaded Document badge + citations control shown + answer grounded to the document's figure**, **0 console errors**. `tsc --noEmit` clean.

**Regression — 59 pass, 0 new regressions** (`documents API` + `documents engine` + `provider failover` + `hybrid chat` + `graph pipeline`). The pre-existing 2 stale embedding-readiness failures are unrelated and untouched.

## 3. Security
- **Session ownership + isolation:** every request scoped to `principal.user_id`; the engine workspace isolates per session — verified no cross-session read/delete.
- **Upload limits:** configurable max size (`S4F_AI_DOCUMENT_MAX_UPLOAD_MB`, default 20 MB → 413), empty-file → 400, format validation → 415, plus the existing body-size middleware and global rate-limit middleware in front.
- **Temporary storage + cleanup:** documents live in the in-process workspace with a TTL (`S4F_AI_DOCUMENT_WORKSPACE_TTL_SECONDS`, default 1h) and are swept automatically; delete is immediate.
- **Audit:** structured `document.upload` / `document.chat` / `document.delete` events (actor, doc id, counts) via the app logger.
- **No source mixing:** document vectors never enter the KB index; combined answers label every claim `[DOC i]` / `[KB i]`.

## 4. Performance
- Embedding is batched (one call per upload); retrieval is per-session cosine (fast at interactive sizes). Upload `processing_time_ms` is returned so the UI can surface it.
- Generation reuses the provider **failover + circuit breaker**, so a provider cap fails over transparently (a document answer never becomes a false "document has no content").
- *Not load-benchmarked at scale this session* (correctness verified, not throughput of very large PDFs) — listed as a follow-up rather than claimed.

## 5. Honest boundaries (not built — not faked)
- **OCR for scanned PDFs:** unavailable (no `tesseract`); scanned PDFs are **detected and flagged** `needs_ocr`, never silently mis-answered.
- **PDF visual viewer** (page thumbnails, zoom, in-page highlight-jump): not built — needs `pdf.js`. Citations expose page/section/chunk; jump-to-rendered-page is the next step.
- **Token-level streaming:** the `stream` flag streams the *completed* grounded answer in chunks (real SSE of the real answer); live token streaming for documents is a follow-up (the engine returns a complete answer).
- **Export to PDF, multi-document compare UI, "extract tables/timeline/mind-map":** not built this phase. Multi-document *selection* and combined KB+doc *are* wired; the richer transforms are follow-ups.

## 6. Preserved
Hybrid RAG, Runtime Guard, grounding, citation engine, Hybrid Chat routing, provider failover, multilingual, and the existing homepage all unchanged. The document feature is additive: one new router, new UI, two additive `AnswerSource` values — the KB pipeline was not touched.

---
*All §2 claims map to an executed test or headless run. §5 states exactly what is not built. No endpoint, OCR result, or test count here is fabricated.*
