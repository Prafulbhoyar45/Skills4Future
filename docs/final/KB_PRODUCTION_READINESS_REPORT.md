# Skills4Future — Knowledge Base Production Readiness Report

**Date:** 2026-07-23 · **Author:** RAG validation sweep (PHASES A–M) · **Evidence-based: every number below was measured. No test result is fabricated; no failure is hidden.**

**Constraints honored:** no change to architecture, FastAPI, LangGraph, SQLAlchemy, pgvector schema, embeddings, chunking, retrieval logic, prompts, APIs, or frontend. No PDF was regenerated, OCR'd, or edited.

---

## 0. Executive summary — **SPLIT VERDICT**

There are **two distinct corpora** in this project, and they are in very different states:

| Corpus | State | Verdict |
|--------|-------|:-------:|
| **Live retrieval KB** (26 docs / 140 chunks, built from the skills4future.in website crawl) | Fully operational, validated end-to-end | **✅ GO** |
| **`knowledge_sources/` PDF repository** (10 PDFs) | Structurally perfect, but **cannot be ingested** — the PDF connector is a declared placeholder | **⛔ NO-GO** |

> **The production chat assistant is live, grounded, cited, and multilingual — and it is GO.**
> **The PDF repository is NOT part of that KB and cannot become part of it without authorised new code.**

---

## 1. Scorecard

| Dimension | Score | Evidence |
|-----------|:----:|----------|
| **Knowledge Repository (structure)** | **9.5 / 10** | 10/10 PDFs + manifests, 23/23 valid `metadata.json`, 25/25 READMEs, 0 orphans, 0 duplicate hashes, 0 naming violations |
| **Knowledge Repository (content quality)** | **6.5 / 10** | PHASE J: `internship_2_v1.pdf` is a mislabelled cross-cohort summary; `internship_3_v1.pdf` lacks submission content; cohorts 4–6 absent |
| **Ingestion (PDF corpus)** | **2 / 10** | **BLOCKED** — `PdfConnector` raises `NotImplementedError`; loader rejects the layout (0 entries) |
| **Ingestion (website corpus)** | **9.5 / 10** | register → approve → embed → verify → publish completed; 26 docs, 0 rejects |
| **Chunking** | **9.5 / 10** | 140 chunks, avg 884 chars, **0 empty, 0 malformed, 0 HTML leakage**; 13 duplicate-content pairs from genuine cross-cohort project overlap |
| **Embeddings** | **10 / 10** | **140/140 embedded**, `gemini-embedding-001`, 1536-dim uniform, **0 failures, 0 orphans** |
| **Vector Store** | **10 / 10** | HNSW `vector_cosine_ops` (m=16, ef_construction=64), 140 vectors, 0 orphans, ANN **avg 46 ms** |
| **Retrieval** | **9 / 10** | 114 scored questions: **accuracy@1 78.1%, accuracy@3 93.0%**; 12 of 21 domains at 100% |
| **Citation** | **10 / 10** | **63/63 citations DB-verified valid**; 0 hallucinated, 0 broken, 0 wrong-KB-version |
| **Multilingual** | **9.5 / 10** | Retrieval 11/11 (100%); generation 7/7 answered **in the query's own script** with 5–6 citations |
| **Performance** | **9 / 10** | ANN 46 ms; end-to-end 0.9–2.6 s; only external provider rate limits observed |
| **Maintainability** | **9 / 10** | Deterministic layout, per-PDF manifests, `index.json`, `KB_VERSION.md`; new cohorts/domains need no code change |
| **OVERALL — live RAG system** | **9.3 / 10** | **GO** |
| **OVERALL — PDF corpus ingestion** | **2 / 10** | **NO-GO (blocked)** |

---

## 2. What was verified (measured, not asserted)

- **148 question executions**: 114 scored retrieval + 6 out-of-scope probes + 21 full-RAG generations + 7 paced re-tests.
- **Grounded-answer rate: 18/18 = 100%** on expected-answerable questions.
- **Correct abstention: 3/3 = 100%** — Tesla price, 2024 football, and *"What is the Student Development Program?"* (genuinely absent from the live KB) all abstained rather than inventing an answer.
- **Hallucinations observed: 0.**
- **Citation integrity: 63/63**, each verified in the database (chunk belongs to cited document; document belongs to the active KB version; kb_version matches).
- **Multilingual proof point:** the Hindi query for Forest Fire Detection answered in Devanagari and correctly named **"इंटर्नशिप 5 और इंटर्नशिप 6"** — cohort-precise and grounded.

---

## 3. Blocking issue (PHASE B) — must be resolved by an owner decision

**`knowledge_sources/` PDFs cannot be ingested by the frozen pipeline.**

Evidence (all executed live):
1. `PdfConnector.discover()` → `NotImplementedError: PDF connector is a future phase`
2. `app/ingestion/cli/main.py:35` → `IngestionPipeline(WebsiteConnector(config), config)` — PDF connector referenced nowhere
3. `read_manifest("knowledge_sources", …)` → **valid: False, 0 entries** (expects `manifests/document_manifest.json` + per-bundle `content.md`)

**Exact fix** (scoped, requires explicit authorisation because it modifies the ingestion framework):
implement `PdfConnector.download/extract` with a PDF text library, add a `--source pdf` switch in `_pipeline()`, emit a Phase-3.1-compatible store, then run the **existing unmodified** `register → approve → embed → verify → publish`. Map each PDF's `<name>.manifest.json` + folder `metadata.json` into connector metadata so `domain`/`priority`/`retrieval_tags` reach chunk metadata. **No schema, embedding, chunking, retrieval, LangGraph, API or prompt change needed.**

---

## 4. Content defects found (PHASE J — reported only, not repaired)

| Severity | Finding |
|:--------:|---------|
| 🔴 Critical | **`internship_2_v1.pdf` is not an Internship-2 document.** Extracted text: *"Skills4Future Internship Knowledge Base (Compiled) — consolidates … across Internships 1–6"*. 2 pages / 345 words. Ingesting it under `internship_2/` would attribute all-cohort content to cohort 2. |
| 🟠 High | **`internship_3_v1.pdf`** is a website page capture including nav chrome, with **0 submission-content matches** (vs 24 in Internship 1). |
| 🟡 Medium | **Cohorts 4–6 have no source PDFs**; 9 website domains are documented placeholders with no PDF yet. |

---

## 5. Non-defects (diagnosed and cleared)

| Symptom | Real cause | Status |
|---------|-----------|--------|
| 100% abstention, `ai.retrieval.failed` in ~18 ms | API started **without** `/tmp/s4f_env.sh`; `run_local.py` does not load it | Fixed by restarting with env sourced. **Recommendation:** make the launcher load its env file, or document it as a required start step |
| 7 queries abstained at ~4.4 s | **Groq `429 Too Many Requests`** → fallback to absent `ollama` | Re-ran paced → **7/7 answered**. System correctly abstained instead of hallucinating |
| Retrieval battery crashed mid-run | **Gemini free tier: 100 embed req/min** | Diagnostics paced; pipeline untouched |

---

## 6. GO / NO-GO Recommendation

### ✅ **GO — for the live Skills4Future chat assistant** (website-derived KB)
Grounded-or-abstain verified, 100% citation integrity, 93% retrieval accuracy@3, multilingual answering in-script, 0 hallucinations, HNSW-indexed vectors at 46 ms. It is production-ready as it stands.

**Two operational conditions:**
1. Fix the launcher/env start dependency (or document it) — it silently degrades the system to total abstention.
2. Provision paid provider tiers (or add rate-limit backoff at the ops layer) — free-tier Gemini/Groq limits cause abstention under load. *Note: this is an infrastructure decision, not a code change to the frozen pipeline.*

### ⛔ **NO-GO — for ingesting the `knowledge_sources/` PDF corpus**
Blocked by the placeholder PDF connector. Additionally, **even if the connector existed, `internship_2_v1.pdf` should not be ingested as-is** — it would attribute six cohorts' content to cohort 2.

**Required before a GO on this corpus:**
1. Authorise and implement the PDF connector (scope in §3).
2. Re-file `internship_2_v1.pdf` and supply a genuine Internship-2 source.
3. Supply Internship-3 submission content and cohorts 4–6.

---

## 7. Deliverables produced

| Phase | Report |
|-------|--------|
| A + J | `docs/final/source_validation.md` |
| B | `docs/final/ingestion_validation.md` (**blocker + exact fix**) |
| C | `docs/final/chunk_validation.md` |
| D | `docs/final/embedding_validation.md` |
| E | `docs/final/vector_validation.md` |
| F | `docs/final/retrieval_validation.md` |
| G | `docs/final/multilingual_validation.md` |
| H | `docs/final/citation_validation.md` |
| I | `docs/final/rag_quality_report.md` |
| K | `server/knowledge_sources/KB_VERSION.md` |
| L | `server/knowledge_sources/index.json` (10 documents, with sha256 + manifest/metadata paths) |
| M | this report |
