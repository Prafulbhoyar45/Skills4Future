"""Retrieval diagnostics (debug-only). Embeddings + pgvector only — no LLM (quota-immune).

Proves, with real scores, whether a query retrieves the expected documents and validates the
multilingual + task_type hypotheses. Reuses the app's VectorStore + filters (no new abstractions).
"""

from __future__ import annotations

import asyncio
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import google.generativeai as genai
from sqlalchemy import select

from app.ai.contracts import RetrievalFilter
from app.ai.retrieval.vector_store import VectorStore
from app.config import get_settings
from app.infrastructure.persistence.engine import get_sessionmaker
from app.infrastructure.persistence.enums import RoleType
from app.infrastructure.persistence.models import Document
from app.infrastructure.persistence.models.knowledge import KnowledgeBaseVersion

QUERIES = [
    ("EN", "What is Skills4Future?"),
    ("EN-paraphrase", "Tell me about Skills4Future"),
    ("EN-generic", "What is this program?"),
    ("HI", "स्किल्स4फ्यूचर क्या है?"),
    ("GU", "સ્કિલ્સ4ફ્યુચર શું છે?"),
    ("HI-roman", "Skills4Future kya hai?"),
    ("GU-roman", "Skills4Future shu chhe?"),
    ("OUT-OF-SCOPE", "What is the price of a Tesla Model 3?"),
]


def embed(text: str, task_type: str, dim: int) -> list[float]:
    r = genai.embed_content(
        model="models/gemini-embedding-001",
        content=text,
        task_type=task_type,
        output_dimensionality=dim,
    )
    v = r["embedding"]
    n = sum(x * x for x in v) ** 0.5
    return [x / n for x in v] if n else v


async def main() -> None:
    settings = get_settings()
    genai.configure(api_key=settings.ai.gemini_api_key)
    dim = settings.database.embedding_dimension
    sm = get_sessionmaker()

    async with sm() as session:
        kb_id = (
            await session.execute(
                select(KnowledgeBaseVersion.id).where(KnowledgeBaseVersion.is_active.is_(True))
            )
        ).scalar_one()
        docmap = dict((await session.execute(select(Document.id, Document.title))).all())
        store = VectorStore(session)

        async def search(vec, *, language, top_k=6):
            flt = RetrievalFilter(role=RoleType.TRAINER, language=language, kb_version_id=kb_id)
            return await store.similarity_search(vec, flt, top_k=top_k)

        def title_of(d_id):
            return (docmap.get(d_id) or "?")[:34]

        print(f"active KB={kb_id}  dim={dim}\n" + "=" * 78)
        for tag, q in QUERIES:
            vec = embed(q, "retrieval_query", dim)
            # language=None → English KB retrievable regardless of query language (the fix).
            hits = await search(vec, language=None)
            top = hits[0].score if hits else 0.0
            has_home = any(("Edunet Foundation" in (docmap.get(h.document_id) or "")) for h in hits)
            print(f"\n[{tag}] {q!r}")
            print(f"   top_score={top:.4f}  hits={len(hits)}  homepage_in_top={has_home}")
            for h in hits[:4]:
                print(f"     {h.score:.4f}  {title_of(h.document_id):34} {h.content[:52]!r}")

        # A/B: language filter en vs None for a Hindi query (proves the multilingual bug).
        print("\n" + "=" * 78 + "\nA/B language filter (Hindi query):")
        vec = embed("स्किल्स4फ्यूचर क्या है?", "retrieval_query", dim)
        for lang in ("hi", "en", None):
            hits = await search(vec, language=lang)
            print(
                f"   language={lang!s:5} -> hits={len(hits)}  top={hits[0].score if hits else 0:.4f}"
            )

        # A/B: task_type retrieval_query vs retrieval_document for the query embedding.
        print("\nA/B query task_type (English query, language=None):")
        for tt in ("retrieval_query", "retrieval_document"):
            hits = await search(embed("What is Skills4Future?", tt, dim), language=None)
            print(
                f"   {tt:20} -> top={hits[0].score if hits else 0:.4f}  homepage_in_top="
                f"{any(("Edunet Foundation" in (docmap.get(h.document_id) or "")) for h in hits)}"
            )


if __name__ == "__main__":
    asyncio.run(main())
