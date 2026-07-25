"""One-off migration: re-embed the ACTIVE knowledge base with Gemini embeddings.

Non-destructive & reversible:
  * ADDS one Gemini (1536-d) embedding row per active-KB chunk into the existing
    ``embeddings.vector`` column (embed_model_version='gemini:gemini-embedding-001').
  * KEEPS the existing bge-m3 rows (``embeddings.vector_1024``) → instant rollback.
  * Flips the active kb_version provenance to gemini/1536 at the end.

No application logic is changed — this reuses the app's own EmbeddingService + the
existing GeminiEmbeddingAdapter. Idempotent: chunks that already have a Gemini row are
skipped. Run with the Gemini env active (provider=gemini, dim=1536, GOOGLE_API_KEY set).
"""
from __future__ import annotations

import asyncio
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from sqlalchemy import select, text

from app.ai.embeddings.service import EmbeddingService
from app.ai.providers.adapters import GeminiEmbeddingAdapter
from app.config import get_settings
from app.infrastructure.persistence.engine import get_sessionmaker
from app.infrastructure.persistence.models.knowledge import (
    Chunk,
    Embedding,
    KnowledgeBaseVersion,
)

TAG = "gemini:gemini-embedding-001"
MODEL = "gemini-embedding-001"
DIM = 1536


async def main() -> None:
    s = get_settings()
    # Explicit Gemini adapter at 1536 — independent of any ambient provider override.
    emb = EmbeddingService(
        GeminiEmbeddingAdapter(DIM), model=MODEL, expected_dimension=DIM,
        max_retries=s.ai.max_retries,
    )
    sm = get_sessionmaker()
    async with sm() as session:
        kb = (
            await session.execute(select(KnowledgeBaseVersion).where(KnowledgeBaseVersion.is_active))
        ).scalar_one()
        chunks = list(
            (await session.execute(select(Chunk).where(Chunk.kb_version_id == kb.id))).scalars().all()
        )
        print(f"active KB={kb.id}  chunks={len(chunks)}")

        already = set(
            (
                await session.execute(
                    text(
                        "SELECT chunk_id FROM embeddings "
                        "WHERE embed_model_version=:t AND chunk_id = ANY(:ids)"
                    ),
                    {"t": TAG, "ids": [c.id for c in chunks]},
                )
            ).scalars().all()
        )
        todo = [c for c in chunks if c.id not in already]
        print(f"to embed with Gemini: {len(todo)}  (skipping {len(already)} already done)")

        done = 0
        for c in todo:
            vec = (await emb.embed_texts([c.content]))[0]
            if len(vec) != DIM:
                raise SystemExit(f"unexpected dim {len(vec)} for chunk {c.id}")
            session.add(Embedding(chunk_id=c.id, vector=vec, vector_1024=None, embed_model_version=TAG))
            done += 1
            if done % 20 == 0:
                await session.commit()
                print(f"  committed {done}/{len(todo)}")
            await asyncio.sleep(0.35)  # gentle pacing for the Gemini free tier
        await session.commit()

        # Flip provenance so health + tooling report the active space as gemini/1536.
        kb.embedding_provider = "gemini"
        kb.embedding_model = MODEL
        kb.embedding_dimension = DIM
        await session.commit()

        # verify
        cnt = (
            await session.execute(
                text(
                    "SELECT count(*) FROM embeddings e JOIN chunks c ON c.id=e.chunk_id "
                    "WHERE c.kb_version_id=:kb AND e.vector IS NOT NULL"
                ),
                {"kb": kb.id},
            )
        ).scalar_one()
        print(f"DONE: active-KB chunks with a Gemini (1536) vector = {cnt}/{len(chunks)}")


if __name__ == "__main__":
    asyncio.run(main())
