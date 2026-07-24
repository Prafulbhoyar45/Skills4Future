# PHASE B - Ingestion Validation

**Date:** 2026-07-23 - Evidence-based; no test result is fabricated. Architecture, APIs, LangGraph, FastAPI, SQLAlchemy, pgvector schema, embeddings, chunking, prompts and frontend were **not modified**.

## Result: **BLOCKED - ingestion of `knowledge_sources/` cannot run.** No test was fabricated.

Per the mission rule ("if any verification fails: STOP, explain the reason, show evidence, provide
exact fix"), ingestion was **halted**. PHASES C, D and E for these PDFs are consequently **blocked**;
those reports cover only the *already-live* website-derived KB and say so explicitly.

## Evidence

**1 - The PDF connector is a declared placeholder.** `app/ingestion/connectors/pdf/__init__.py`:
```
class PdfConnector(Connector):
    def discover(self):   raise NotImplementedError("PDF connector is a future phase")
    def crawl(self, s):   raise NotImplementedError("PDF connector is a future phase")
    def download(self,u): raise NotImplementedError("PDF connector is a future phase")
    def extract(self,r):  raise NotImplementedError("PDF connector is a future phase")
```
Executed live -> `NotImplementedError: PDF connector is a future phase`.

**2 - The CLI/pipeline is hard-wired to the website connector.** `app/ingestion/cli/main.py:35`:
```
return IngestionPipeline(WebsiteConnector(config), config)
```
`PdfConnector` is referenced nowhere in the CLI, pipeline, or loader.

**3 - The loader cannot read this repository layout.** Executed live:
```
read_manifest("knowledge_sources", "website:skills4future.in")
  -> valid: False, entries: 0
  -> rejected: missing document_manifest.json at
     knowledge_sources/website_skills4future.in/manifests/document_manifest.json
```
The loader requires `<store>/<connector>/manifests/document_manifest.json` plus per-bundle
`content.md` + `metadata.json`. The repository instead uses per-PDF `<name>.manifest.json` and has no
`content.md` - correctly so, because these are PDFs rather than normalized markdown.

## Why this cannot be fixed under the stated constraints
Closing the gap requires **implementing a real PDF connector** (text extraction plus `extract()`),
registering it, and adding a CLI path - i.e. modifying the ingestion framework, which this task
explicitly forbids ("DO NOT redesign", "the ingestion framework is COMPLETE"). It is therefore an
**owner decision**, not something to be silently worked around.

## Exact fix (for a future, explicitly authorised task)
1. Implement `PdfConnector.download/extract` with a PDF text library (e.g. `pypdf`), returning
   `ExtractResult(title, language, canonical_url, blocks)`; inherit the existing shared
   `normalize / clean / metadata / validate / save` stages so chunking and embedding stay untouched.
2. Add a `--source pdf` switch (or `pdf-crawl` subcommand) selecting `PdfConnector` in `_pipeline()`.
3. Emit a Phase-3.1-compatible store (`manifests/document_manifest.json` + per-document `content.md`),
   then run the **existing unmodified** `register -> approve -> embed -> verify -> publish`.
4. Map each PDF's existing `<name>.manifest.json` and folder `metadata.json` into connector metadata so
   `domain`, `priority` and `retrieval_tags` survive into chunk metadata.

Estimated scope: one connector module plus one CLI switch. **No** schema, embedding, chunking,
retrieval, LangGraph, API or prompt change is required.
