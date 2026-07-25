"""Session-isolated, ephemeral document workspace.

This is **Source B** — a second retrieval source, fully independent of the Knowledge Base:

* Uploaded-document vectors live ONLY here (in-process, per session). They are **never** written to
  the KB ``embeddings`` table and never participate in KB retrieval → "never merge embeddings,
  never mix indexes" is structural, not a convention.
* Storage is keyed by ``session_id``; one session can never read another's documents (isolation).
* Entries carry a TTL and are swept on access → "temporary workspace + automatic cleanup".

Embeddings are produced by the SAME ``EmbeddingService`` (bge-m3) the KB uses — reusing the
production embedder, not a second one — but the *vectors are stored separately*.
"""

from __future__ import annotations

import math
import time
import uuid
from dataclasses import dataclass, field

from app.ai.documents.contracts import DocChunk, ParsedDocument
from app.ai.documents.parser import parse
from app.logging import LogChannel, get_logger

_log = get_logger(LogChannel.AI)

# chunking (dedicated to documents; the KB chunker is not reused so the KB path is untouched)
_CHUNK_CHARS = 900
_CHUNK_OVERLAP = 150


def _chunk_page_text(text: str) -> list[str]:
    text = text.strip()
    if not text:
        return []
    if len(text) <= _CHUNK_CHARS:
        return [text]
    out: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + _CHUNK_CHARS, len(text))
        # prefer to break on a sentence/paragraph boundary near the window end
        window = text[start:end]
        brk = max(window.rfind("\n"), window.rfind(". "))
        if end < len(text) and brk > _CHUNK_CHARS * 0.5:
            end = start + brk + 1
        out.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - _CHUNK_OVERLAP, start + 1)
    return [c for c in out if c]


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


@dataclass
class _DocEntry:
    parsed: ParsedDocument
    chunks: list[DocChunk]
    created_at: float
    status: str = "ready"


@dataclass
class _Session:
    docs: dict[uuid.UUID, _DocEntry] = field(default_factory=dict)
    last_seen: float = 0.0


@dataclass
class DocHit:
    chunk: DocChunk
    score: float


class DocumentWorkspace:
    """In-process, session-scoped store of uploaded documents + their vectors."""

    def __init__(self, embedder, *, ttl_seconds: float = 3600.0, clock=time.monotonic):
        # `embedder` must expose `async embed_texts(list[str]) -> list[list[float]]` (the bge-m3
        # EmbeddingService). Reused, not reimplemented.
        self._embedder = embedder
        self._ttl = ttl_seconds
        self._clock = clock
        self._sessions: dict[str, _Session] = {}

    # ---------------- lifecycle ----------------
    def _sweep(self) -> None:
        now = self._clock()
        for sid in list(self._sessions):
            if now - self._sessions[sid].last_seen > self._ttl:
                del self._sessions[sid]

    def _session(self, session_id: str, *, create: bool = False) -> _Session | None:
        self._sweep()
        sess = self._sessions.get(session_id)
        if sess is None and create:
            sess = self._sessions[session_id] = _Session()
        if sess is not None:
            sess.last_seen = self._clock()
        return sess

    # ---------------- ingestion ----------------
    async def add_document(self, session_id: str, filename: str, data: bytes) -> ParsedDocument:
        """Parse → chunk → embed → index into this session only. Returns the parsed doc."""
        parsed = parse(filename, data)
        chunks: list[DocChunk] = []
        pending: list[tuple[int, int | None, str | None, str]] = []
        ordinal = 0
        for page in parsed.pages:
            for text in _chunk_page_text(page.text):
                pending.append((ordinal, page.page_no, page.section, text))
                ordinal += 1
        vectors = await self._embedder.embed_texts([t for *_, t in pending]) if pending else []
        for (ordn, page_no, section, text), vec in zip(pending, vectors):
            chunks.append(DocChunk(
                doc_id=parsed.doc_id, doc_name=parsed.name, chunk_id=uuid.uuid4(),
                ordinal=ordn, page=page_no, section=section, text=text, vector=list(vec),
            ))
        sess = self._session(session_id, create=True)
        assert sess is not None
        sess.docs[parsed.doc_id] = _DocEntry(parsed=parsed, chunks=chunks, created_at=self._clock())
        _log.info("ai.document.indexed", extra={
            "event": "ai.document.indexed", "session": session_id[:8],
            "doc": parsed.name, "chunks": len(chunks), "scanned": parsed.scanned_image_only,
        })
        return parsed

    # ---------------- retrieval (Source B) ----------------
    async def retrieve(
        self, session_id: str, query: str, *, top_k: int = 6,
        doc_ids: list[uuid.UUID] | None = None,
    ) -> list[DocHit]:
        sess = self._session(session_id)
        if sess is None or not sess.docs:
            return []
        qvec = (await self._embedder.embed_texts([query]))[0]
        pool: list[DocChunk] = []
        for did, entry in sess.docs.items():
            if doc_ids is None or did in doc_ids:
                pool.extend(entry.chunks)
        scored = [DocHit(chunk=c, score=_cosine(qvec, c.vector)) for c in pool if c.vector]
        scored.sort(key=lambda h: h.score, reverse=True)
        return scored[:top_k]

    # ---------------- admin ----------------
    def list_documents(self, session_id: str) -> list[dict]:
        sess = self._session(session_id)
        if sess is None:
            return []
        return [
            {
                "doc_id": str(e.parsed.doc_id), "name": e.parsed.name,
                "format": e.parsed.fmt.value, "pages": e.parsed.page_count,
                "chunks": len(e.chunks), "status": e.status,
                "scanned_image_only": e.parsed.scanned_image_only,
            }
            for e in sess.docs.values()
        ]

    def delete_document(self, session_id: str, doc_id: uuid.UUID) -> bool:
        sess = self._session(session_id)
        if sess and doc_id in sess.docs:
            del sess.docs[doc_id]
            return True
        return False

    def clear_session(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)

    def stats(self) -> dict:
        return {
            "sessions": len(self._sessions),
            "documents": sum(len(s.docs) for s in self._sessions.values()),
        }
