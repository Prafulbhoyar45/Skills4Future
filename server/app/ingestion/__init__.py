"""Enterprise Knowledge Ingestion Framework (Phase 3.1).

A GENERIC, connector-based ingestion subsystem that produces **normalized knowledge**
(clean Markdown + metadata + manifests) ready for the existing Knowledge Platform
(Phase 2.4) and Embedding Service (Phase 2.5) to consume in a later phase.

It does NOT — by design — generate embeddings, index vectors, retrieve, call an LLM, or do
any inference. It only *prepares* knowledge: discover → download → extract → clean →
normalize → metadata → validate → deduplicate → store.

The website connector for https://skills4future.in/ is the FIRST connector; the framework is
source-agnostic (future: PDF/DOCX/PPT/SharePoint/Confluence/GitHub Wiki/S3/REST/local folders).
Every connector runs through the same pipeline — none may bypass it.

Stdlib-only: the pipeline (extract/clean/normalize/metadata/validate/dedup/store/manifest) runs
offline on fixture HTML; only the live crawler performs network I/O (urllib).
"""

CONNECTOR_FRAMEWORK_VERSION = "3.1.0"
