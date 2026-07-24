"""Internship-knowledge retrieval validation (debug-only, embeddings+pgvector, no LLM).

Runs the task's 12 internship/project/submission/week questions against the ACTIVE KB and
prints the top retrieved chunks with scores + snippets, so we can see, with real evidence,
whether the current KB already answers them precisely (per-week / per-project granularity).
Reuses the app's VectorStore + filters. No new abstractions, no writes.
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
    ("projects-i5", "What projects are available in Internship 5?"),
    ("forest-fire", "Which internship teaches Forest Fire Detection?"),
    ("submit-w2", "What should I submit in Week 2?"),
    ("adv-duration", "What is the duration of the Advanced course?"),
    ("eligible-i3", "Who is eligible for Internship 3?"),
    ("w3-deliverable", "What is the Week 3 deliverable?"),
    ("github", "What GitHub submission is required?"),
    ("chatbot-nlp", "Which internship includes Chatbot using NLP?"),
    ("powerbi", "What Power BI projects are available?"),
    ("submit-w1", "How do I submit Week 1?"),
    ("benefits-i2", "What are the benefits of Internship 2?"),
    ("aiml-i6", "Which AI/ML projects are available in Internship 6?"),
]
MULTILINGUAL = [
    ("EN", "What projects are in the internship?"),
    ("HI", "इंटर्नशिप में कौन से प्रोजेक्ट हैं?"),
    ("GU", "ઇન્ટર્નશિપમાં કયા પ્રોજેક્ટ છે?"),
    ("HI-roman", "Internship me kaun se project hain?"),
    ("GU-roman", "Internship ma kaya project chhe?"),
]


def embed(text: str, dim: int) -> list[float]:
    r = genai.embed_content(
        model="models/gemini-embedding-001",
        content=text,
        task_type="retrieval_query",
        output_dimensionality=dim,
    )
    v = r["embedding"]
    n = sum(x * x for x in v) ** 0.5
    return [x / n for x in v] if n else v


async def main() -> None:
    s = get_settings()
    genai.configure(api_key=s.ai.gemini_api_key)
    dim = s.database.embedding_dimension
    sm = get_sessionmaker()
    async with sm() as session:
        kb_id = (
            await session.execute(
                select(KnowledgeBaseVersion.id).where(KnowledgeBaseVersion.is_active.is_(True))
            )
        ).scalar_one()
        docmap = dict((await session.execute(select(Document.id, Document.title))).all())
        store = VectorStore(session)

        async def search(q, top_k=5):
            vec = embed(q, dim)
            flt = RetrievalFilter(role=RoleType.TRAINER, language=None, kb_version_id=kb_id)
            return await store.similarity_search(vec, flt, top_k=top_k)

        print(f"active KB={kb_id}\n" + "=" * 90)
        for tag, q in QUERIES:
            hits = await search(q)
            print(f"\n[{tag}] {q}")
            print(f"   top={hits[0].score:.4f}  hits={len(hits)}" if hits else "   NO HITS")
            for h in hits[:3]:
                t = (docmap.get(h.document_id) or "?")[:30]
                print(f"     {h.score:.3f}  {t:30} {h.content[:70].strip()!r}")
        print("\n" + "=" * 90 + "\nMULTILINGUAL (same intent, 5 languages):")
        for tag, q in MULTILINGUAL:
            hits = await search(q)
            t = (docmap.get(hits[0].document_id) or "?")[:30] if hits else "-"
            print(
                f"   [{tag:9}] top={hits[0].score:.4f}  ->  {t!r}"
                if hits
                else f"   [{tag}] NO HITS"
            )


if __name__ == "__main__":
    asyncio.run(main())
