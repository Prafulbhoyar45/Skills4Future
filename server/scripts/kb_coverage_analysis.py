"""Knowledge coverage analysis — corpus-based, embedding-free.

Measures whether the ACTIVE knowledge base CONTAINS the knowledge needed to answer each benchmark
question, independently of the retriever. This deliberately isolates KNOWLEDGE from RETRIEVAL: a
question can only be blamed on retrieval once we have proven the knowledge is present.

Read-only. No pipeline, prompt, retrieval, embedding or schema change.

Method: for each question, take its content terms (stopwords removed) and measure
  * corpus_coverage — fraction of terms present anywhere in the KB
  * best_chunk      — the highest fraction of those terms co-occurring in a SINGLE chunk
`best_chunk` is the answerability signal: grounded answers need the facts together in retrievable
context, not scattered across the corpus.
"""

from __future__ import annotations

import asyncio
import json
import re
import sys
from collections import Counter

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from scripts.kb_benchmark_500 import Q  # single source of truth for the benchmark
from sqlalchemy import select

from app.infrastructure.persistence.engine import get_sessionmaker
from app.infrastructure.persistence.models import Chunk, Document
from app.infrastructure.persistence.models.knowledge import KnowledgeBaseVersion

STOP = {
    "what",
    "is",
    "the",
    "a",
    "an",
    "are",
    "do",
    "does",
    "did",
    "how",
    "who",
    "whom",
    "when",
    "where",
    "which",
    "why",
    "can",
    "could",
    "should",
    "would",
    "will",
    "shall",
    "i",
    "me",
    "my",
    "we",
    "our",
    "you",
    "your",
    "they",
    "them",
    "their",
    "it",
    "its",
    "of",
    "in",
    "on",
    "at",
    "to",
    "for",
    "from",
    "by",
    "with",
    "and",
    "or",
    "but",
    "if",
    "then",
    "than",
    "that",
    "this",
    "these",
    "those",
    "be",
    "been",
    "being",
    "was",
    "were",
    "am",
    "have",
    "has",
    "had",
    "get",
    "got",
    "any",
    "all",
    "some",
    "there",
    "here",
    "about",
    "after",
    "before",
    "during",
    "into",
    "out",
    "up",
    "down",
    "more",
    "most",
    "much",
    "many",
    "need",
    "want",
    "tell",
    "show",
    "give",
    "make",
    "know",
    "s4f",
    "skills4future",
    "programme",
    "program",
    "please",
    "s",
}
COVERED, PARTIAL, MISSING = "covered", "partial", "missing"


def terms(question: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", question.lower())
    return [w for w in words if len(w) > 2 and w not in STOP]


async def main() -> None:
    sm = get_sessionmaker()
    async with sm() as session:
        kb = (
            await session.execute(
                select(KnowledgeBaseVersion.id).where(KnowledgeBaseVersion.is_active.is_(True))
            )
        ).scalar_one()
        rows = (
            await session.execute(
                select(Chunk.content, Document.title)
                .join(Document, Document.id == Chunk.document_id)
                .where(Chunk.kb_version_id == kb)
            )
        ).all()

    chunks = [(c or "").lower() for c, _t in rows]
    titles = [t or "" for _c, t in rows]
    corpus = "\n".join(chunks)
    print(f"active KB: {len(chunks)} chunks, {len(set(titles))} documents, {len(corpus):,} chars")
    print(f"benchmark: {len(Q)} questions\n")

    results = []
    for idx, (topic, diff, q) in enumerate(Q, 1):
        ts = terms(q)
        if not ts:
            continue
        present = [t for t in ts if t in corpus]
        corpus_cov = len(present) / len(ts)
        best, best_title = 0.0, ""
        for ch, ti in zip(chunks, titles, strict=False):
            hit = sum(1 for t in ts if t in ch) / len(ts)
            if hit > best:
                best, best_title = hit, ti
        verdict = COVERED if best >= 0.60 else (PARTIAL if best >= 0.35 else MISSING)
        results.append(
            {
                "n": idx,
                "topic": topic,
                "difficulty": diff,
                "question": q,
                "terms": len(ts),
                "corpus_coverage": round(corpus_cov, 3),
                "best_chunk": round(best, 3),
                "best_source": best_title[:58],
                "verdict": verdict,
                "missing_terms": [t for t in ts if t not in corpus][:6],
            }
        )

    with open("kb_coverage_results.json", "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=1)

    n = len(results)
    print("=== KNOWLEDGE PRESENCE (can the KB answer this at all?) ===")
    for k, v in Counter(r["verdict"] for r in results).most_common():
        print(f"  {k:9} {v:4}  ({v / n * 100:5.1f}%)")

    print("\n=== BY DIFFICULTY ===")
    for d in ("easy", "medium", "hard", "expert"):
        sub = [r for r in results if r["difficulty"] == d]
        if sub:
            cov = sum(1 for r in sub if r["verdict"] == COVERED)
            mis = sum(1 for r in sub if r["verdict"] == MISSING)
            print(
                f"  {d:7} n={len(sub):3}  covered={cov:3} ({cov / len(sub) * 100:5.1f}%)  missing={mis:3}"
            )

    print("\n=== TOPIC COVERAGE MATRIX (sorted worst-first) ===")
    print(f"  {'topic':22}{'n':>4}{'covered':>9}{'partial':>9}{'missing':>9}{'cov%':>7}")
    topics: dict[str, list[dict]] = {}
    for r in results:
        topics.setdefault(r["topic"], []).append(r)
    matrix = []
    for t, rs in topics.items():
        c = sum(1 for r in rs if r["verdict"] == COVERED)
        p = sum(1 for r in rs if r["verdict"] == PARTIAL)
        m = sum(1 for r in rs if r["verdict"] == MISSING)
        matrix.append((t, len(rs), c, p, m, c / len(rs) * 100))
    for t, ln, c, p, m, pct in sorted(matrix, key=lambda x: x[5]):
        print(f"  {t:22}{ln:>4}{c:>9}{p:>9}{m:>9}{pct:>6.0f}%")

    print("\n=== MOST FREQUENTLY MISSING CONCEPTS (absent from the entire corpus) ===")
    missing_terms = Counter()
    for r in results:
        missing_terms.update(r["missing_terms"])
    for term, cnt in missing_terms.most_common(28):
        print(f"  {term:22} absent, blocks {cnt} question(s)")

    with open("kb_coverage_matrix.json", "w", encoding="utf-8") as fh:
        json.dump(
            [
                {
                    "topic": t,
                    "n": ln,
                    "covered": c,
                    "partial": p,
                    "missing": m,
                    "coverage_pct": round(pct, 1),
                }
                for t, ln, c, p, m, pct in matrix
            ],
            fh,
            indent=1,
        )
    print("\nwrote kb_coverage_results.json + kb_coverage_matrix.json")


if __name__ == "__main__":
    asyncio.run(main())
