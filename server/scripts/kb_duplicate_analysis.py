"""KB duplicate analysis (RC3 TASK 2). Read-only.

Pairwise semantic comparison of every document indexed in the ACTIVE knowledge base, using the
platform's existing ``jaccard`` shingle similarity (no new algorithm). Classifies each duplicate
pair by origin (website vs pdf, pdf vs pdf) and by domain, and emits the clean publication set.
"""

from __future__ import annotations

import asyncio
import json
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from sqlalchemy import select

from app.infrastructure.persistence.engine import get_sessionmaker
from app.infrastructure.persistence.models import Chunk, Document
from app.infrastructure.persistence.models.knowledge import KnowledgeBaseVersion
from app.ingestion.deduplicator import jaccard
from app.ingestion.loader.near_duplicates import DEFAULT_NEAR_DUPLICATE_THRESHOLD

# Documents produced by the PDF connector (titles come from each PDF's manifest).
PDF_TITLES = {
    "Skills4Future Capstone Project Stories",
    "Faculty Development Program (Part 2)",
    "Skills4Future Homepage Overview",
    "Skills4Future Impact Stories",
    "Internship 1",
    "Internship 2",
    "Internship 3",
    "Skills4Future Program Partners",
    "Student Development Program",
}
# Quarantined at source (RC2 H-4): must never appear in a published set.
QUARANTINED_TITLES = {"Internship 2"}


def origin(title: str) -> str:
    return "pdf" if title in PDF_TITLES else "website"


async def main() -> None:
    sm = get_sessionmaker()
    async with sm() as session:
        kb = (
            await session.execute(
                select(KnowledgeBaseVersion.id, KnowledgeBaseVersion.version_number).where(
                    KnowledgeBaseVersion.is_active.is_(True)
                )
            )
        ).one()
        kb_id, kb_no = kb
        rows = (
            await session.execute(
                select(Chunk.document_id, Chunk.content, Document.title)
                .join(Document, Document.id == Chunk.document_id)
                .where(Chunk.kb_version_id == kb_id)
            )
        ).all()

    texts: dict[str, list[str]] = {}
    titles: dict[str, str] = {}
    for doc_id, content, title in rows:
        key = str(doc_id)
        texts.setdefault(key, []).append(content or "")
        titles[key] = title or ""
    docs = {k: "\n".join(v) for k, v in texts.items()}

    print(f"active KB version_number={kb_no} id={kb_id}")
    print(f"documents analysed: {len(docs)}\n")

    ids = sorted(docs, key=lambda k: titles[k])
    pairs = []
    for i, a in enumerate(ids):
        for b in ids[i + 1 :]:
            score = jaccard(docs[a], docs[b])
            if score >= DEFAULT_NEAR_DUPLICATE_THRESHOLD:
                pairs.append((a, b, score))

    print(f"=== DUPLICATE PAIRS (threshold {DEFAULT_NEAR_DUPLICATE_THRESHOLD}) : {len(pairs)} ===")
    by_kind: dict[str, int] = {}
    for a, b, s in sorted(pairs, key=lambda p: -p[2]):
        kind = "-".join(sorted((origin(titles[a]), origin(titles[b]))))
        by_kind[kind] = by_kind.get(kind, 0) + 1
        print(f"  {s:.3f}  [{kind:15}] {titles[a][:40]:40} <-> {titles[b][:40]}")
    print(f"\n  by kind: {by_kind or 'none'}")

    # Clean publication set: drop the PDF side of any duplicate pair (website is canonical),
    # then drop quarantined documents.
    drop: set[str] = set()
    for a, b, _s in pairs:
        loser = a if origin(titles[a]) == "pdf" else b
        drop.add(loser)
    for k, t in titles.items():
        if t in QUARANTINED_TITLES:
            drop.add(k)

    keep = [k for k in ids if k not in drop]
    print(f"\n=== CLEAN PUBLICATION SET: {len(keep)} keep / {len(drop)} excluded ===")
    for k in sorted(drop, key=lambda x: titles[x]):
        reason = "quarantined" if titles[k] in QUARANTINED_TITLES else "semantic duplicate"
        print(f"  EXCLUDE  [{origin(titles[k]):7}] {titles[k][:48]:48} ({reason})")
    print()
    for k in keep:
        print(f"  KEEP     [{origin(titles[k]):7}] {titles[k][:60]}")

    out = {
        "kb_version_number": kb_no,
        "analysed": len(docs),
        "duplicate_pairs": [
            {
                "a": titles[a],
                "b": titles[b],
                "similarity": round(s, 4),
                "kind": "-".join(sorted((origin(titles[a]), origin(titles[b])))),
            }
            for a, b, s in sorted(pairs, key=lambda p: -p[2])
        ],
        "keep": [{"id": k, "title": titles[k], "origin": origin(titles[k])} for k in keep],
        "exclude": [
            {
                "id": k,
                "title": titles[k],
                "origin": origin(titles[k]),
                "reason": "quarantined"
                if titles[k] in QUARANTINED_TITLES
                else "semantic duplicate",
            }
            for k in sorted(drop, key=lambda x: titles[x])
        ],
    }
    with open("kb_duplicate_analysis.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
    print("\nwrote kb_duplicate_analysis.json")


if __name__ == "__main__":
    asyncio.run(main())
