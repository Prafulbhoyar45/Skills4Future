"""Knowledge Management bounded context (Phase 2.4).

A governed, versioned knowledge repository — the *content* system of record that the AI
Layer (Phase 2.5) will later embed and retrieve from. This module implements ONLY
knowledge management: storage, registration, parsing/normalization frameworks, the
chunking framework (no embeddings), metadata, validation, versioning, and the approval
workflow.

It reuses the frozen persistence entities (Phase 2.2 — Document, DocumentVersion,
KnowledgeBaseVersion, Chunk, ChunkMetadata) and the backend framework (Phase 2.3 —
events, workers, repositories, UoW). It introduces **no** new database tables and does
**not** change the frozen EDD lifecycle enum.

Explicitly ABSENT (later phases): embeddings, vector search, retriever, reranker,
LangGraph, prompts, LLM calls, chat, upload endpoints.
"""
