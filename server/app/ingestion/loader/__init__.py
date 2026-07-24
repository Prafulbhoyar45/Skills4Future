"""Knowledge Registration, Embedding & Vector Indexing loader (Phase 3.2).

Consumes Phase 3.1 outputs (``document_manifest.json`` + ``content.md`` + ``metadata.json``) and
drives the EXISTING platform services — registration, approval, chunking, embedding, vector
storage, ANN index, publication — with NO duplicate implementations and NO modification to any
existing module. Phase 3.1 is consumed read-only (its crawler/parser/normalizer are untouched).

Pipeline:
    manifest → register → approve → chunk → embed → store vectors → build/verify index → publish

Every stage is observable, resumable, idempotent, versioned, and auditable. The AI Runtime
retrieves the newly published knowledge with no code changes (it reads the active KB version).
"""

LOADER_VERSION = "3.2.0"
