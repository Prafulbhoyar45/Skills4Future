"""Priority-1 impact measurement — per-action attribution against the 295-question benchmark.

Runs the SAME corpus-coverage analyser used for the baseline audit, against corpus variants:

    baseline                     current active KB (131 chunks)
    baseline + A1 ... + A4       each action in isolation  -> individual attribution
    baseline + ALL               the proposed new KB version

Staged documents are chunked with the platform's FROZEN FixedSizeChunkStrategy and the production
chunk size/overlap, so the simulated corpus matches what the loader would actually index.
Read-only: no writes to the database, no pipeline change.
"""

from __future__ import annotations

import asyncio
import json
import sys
from collections import Counter

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from scripts.kb_benchmark_500 import Q
from scripts.kb_coverage_analysis import COVERED, MISSING, PARTIAL, terms
from sqlalchemy import select

from app.config import get_settings
from app.infrastructure.persistence.engine import get_sessionmaker
from app.infrastructure.persistence.models import Chunk
from app.infrastructure.persistence.models.knowledge import KnowledgeBaseVersion
from app.ingestion.loader.manifest_reader import read_manifest
from app.knowledge.chunking.base import ChunkingConfig
from app.knowledge.chunking.strategies import FixedSizeChunkStrategy

ACTIONS = {
    "A1": "a1-internship5-weekly",
    "A2": "a2-register",
    "A3": "a3-eligibility-matrix",
    "A4": "a4-terminology",
}


def classify(ts: list[str], chunks: list[str]) -> tuple[str, float]:
    best = 0.0
    for ch in chunks:
        hit = sum(1 for t in ts if t in ch) / len(ts)
        if hit > best:
            best = hit
    return (COVERED if best >= 0.60 else (PARTIAL if best >= 0.35 else MISSING)), best


def evaluate(chunks: list[str]) -> dict[int, tuple[str, float]]:
    out = {}
    for idx, (_topic, _diff, q) in enumerate(Q, 1):
        ts = terms(q)
        if ts:
            out[idx] = classify(ts, chunks)
    return out


async def main() -> None:
    kb = get_settings().knowledge
    strategy = FixedSizeChunkStrategy()
    config = ChunkingConfig(chunk_size=kb.default_chunk_size, overlap=kb.default_chunk_overlap)
    print(f"chunking (frozen production config): size={config.chunk_size} overlap={config.overlap}")

    sm = get_sessionmaker()
    async with sm() as session:
        active = (
            await session.execute(
                select(KnowledgeBaseVersion.id).where(KnowledgeBaseVersion.is_active.is_(True))
            )
        ).scalar_one()
        base = [
            (c or "").lower()
            for (c,) in (
                await session.execute(select(Chunk.content).where(Chunk.kb_version_id == active))
            ).all()
        ]
    print(f"baseline corpus: {len(base)} chunks")

    staged = read_manifest(".kb-p1-additions", "website:skills4future.in")
    assert staged.valid, staged.rejected
    by_id = {e.document_id: e for e in staged.entries}

    added: dict[str, list[str]] = {}
    for code, doc_id in ACTIONS.items():
        entry = by_id[doc_id]
        drafts = strategy.chunk(entry.markdown, config=config, metadata=None)
        added[code] = [d.content.lower() for d in drafts]
        print(f"  {code}: {entry.title[:52]:52} -> {len(drafts):>3} chunks")

    baseline = evaluate(base)
    variants = {code: evaluate(base + chunks) for code, chunks in added.items()}
    all_chunks = base + [c for chunks in added.values() for c in chunks]
    combined = evaluate(all_chunks)

    def dist(res):
        return Counter(v[0] for v in res.values())

    n = len(baseline)
    print(f"\n=== COVERAGE ({n} questions) ===")
    b = dist(baseline)
    print(
        f"  baseline      covered={b[COVERED]:3} ({b[COVERED] / n * 100:5.1f}%)  "
        f"partial={b[PARTIAL]:3}  missing={b[MISSING]:3}"
    )
    for code in ACTIONS:
        d = dist(variants[code])
        print(
            f"  +{code} only     covered={d[COVERED]:3} ({d[COVERED] / n * 100:5.1f}%)  "
            f"partial={d[PARTIAL]:3}  missing={d[MISSING]:3}   "
            f"[covered {d[COVERED] - b[COVERED]:+d}]"
        )
    c = dist(combined)
    print(
        f"  ALL ACTIONS   covered={c[COVERED]:3} ({c[COVERED] / n * 100:5.1f}%)  "
        f"partial={c[PARTIAL]:3}  missing={c[MISSING]:3}   "
        f"[covered {c[COVERED] - b[COVERED]:+d}]"
    )

    # ---- per-question transitions (combined) + attribution ----
    changed = []
    for idx, (topic, diff, q) in enumerate(Q, 1):
        if idx not in baseline:
            continue
        before, bscore = baseline[idx]
        after, ascore = combined[idx]
        if before == after:
            continue
        credit = [code for code in ACTIONS if variants[code][idx][0] != before]
        changed.append(
            {
                "n": idx,
                "topic": topic,
                "difficulty": diff,
                "question": q,
                "before": before,
                "after": after,
                "before_score": round(bscore, 3),
                "after_score": round(ascore, 3),
                "attributed_to": credit or ["combined"],
            }
        )

    print(f"\n=== QUESTIONS THAT CHANGED STATUS: {len(changed)} ===")
    for r in changed:
        print(
            f"  [{r['before']:7} -> {r['after']:7}] ({','.join(r['attributed_to'])}) "
            f"{r['question'][:62]}"
        )

    print("\n=== ATTRIBUTION (questions improved by each action, in isolation) ===")
    for code, doc in ACTIONS.items():
        imp = [i for i in baseline if variants[code][i][0] != baseline[i][0]]
        upgraded = sum(1 for i in imp if variants[code][i][0] == COVERED)
        print(
            f"  {code} ({doc:24}) improved {len(imp):3} question(s), "
            f"{upgraded} reaching COVERED"
        )

    # topic-level delta
    print("\n=== TOPIC COVERAGE DELTA (only topics that moved) ===")
    tb, ta = {}, {}
    for idx, (topic, _d, _q) in enumerate(Q, 1):
        if idx not in baseline:
            continue
        tb.setdefault(topic, []).append(baseline[idx][0])
        ta.setdefault(topic, []).append(combined[idx][0])
    for t in sorted(tb):
        pb = sum(1 for v in tb[t] if v == COVERED) / len(tb[t]) * 100
        pa = sum(1 for v in ta[t] if v == COVERED) / len(ta[t]) * 100
        if abs(pa - pb) > 0.01:
            print(f"  {t:22} {pb:5.0f}% -> {pa:5.0f}%   ({pa - pb:+.0f} pts)")

    with open("kb_p1_delta.json", "w", encoding="utf-8") as fh:
        json.dump(
            {
                "baseline": dict(dist(baseline)),
                "combined": dict(dist(combined)),
                "changed": changed,
                "chunks_added": {c: len(v) for c, v in added.items()},
            },
            fh,
            indent=1,
        )
    print("\nwrote kb_p1_delta.json")


if __name__ == "__main__":
    asyncio.run(main())
