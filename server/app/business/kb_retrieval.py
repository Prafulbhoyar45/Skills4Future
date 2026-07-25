"""Read-only KB snippet retrieval for combined (KB + uploaded-document) answers.

Extracted from the document router so routers stay thin (architecture-fitness: routers must not
import AI/retrieval internals; the business layer may). Behaviour is unchanged — this is the same
read-only KB query the combined Ask-PDF path already used.
"""

from __future__ import annotations

from sqlalchemy import text as _sql
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.contracts import Citation
from app.ai.embeddings.service import EmbeddingService
from app.ai.providers import build_embedding_adapter
from app.ai.retrieval.filters import RetrievalFilter
from app.ai.retrieval.vector_store import VectorStore
from app.config import get_settings
from app.infrastructure.persistence.enums import ProviderType, RoleType


async def kb_snippets(session: AsyncSession, role: RoleType, question: str, top_k: int = 4):
    """Return up to ``top_k`` ``(text, Citation)`` pairs from the KB for a combined-mode answer."""
    s = get_settings()
    emb = EmbeddingService(
        build_embedding_adapter(ProviderType(s.ai.embedding_provider)),
        model=s.ai.embedding_model, expected_dimension=s.database.embedding_dimension,
        max_retries=s.ai.max_retries,
    )
    qv = (await emb.embed_texts([question]))[0]
    hits = await VectorStore(session).similarity_search(
        qv, RetrievalFilter(role=role, language=None), top_k=top_k)
    if not hits:
        return []
    rows = (await session.execute(
        _sql("SELECT id, content, document_id, kb_version_id FROM chunks WHERE id = ANY(:ids)"),
        {"ids": [h.chunk_id for h in hits]},
    )).mappings().all()
    by_id = {r["id"]: r for r in rows}
    out = []
    for h in hits:
        r = by_id.get(h.chunk_id)
        if not r:
            continue
        out.append((r["content"], Citation(chunk_id=r["id"], document_id=r["document_id"],
                                            kb_version_id=r["kb_version_id"], rank=None)))
    return out
