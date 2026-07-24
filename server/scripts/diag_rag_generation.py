"""Generation + citation validation (debug-only, read-only).

Calls the EXISTING /api/v1/chat endpoint (no API/prompt changes) across domains and languages,
then validates every returned citation against the database: the cited chunk must exist, belong to
the cited document, and that document must be part of the ACTIVE KB version. Measures grounded %,
abstention %, citation validity, and end-to-end latency.
"""

from __future__ import annotations

import asyncio
import sys
import time
import uuid

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import httpx
from sqlalchemy import select

from app.infrastructure.persistence.engine import get_sessionmaker
from app.infrastructure.persistence.models import Chunk, Document, DocumentVersion
from app.infrastructure.persistence.models.knowledge import KnowledgeBaseVersion

API = "http://localhost:8000/api/v1"
CRED = {"email": "trainer@skills4future.local", "password": "Trainer123!"}

# (tag, language, question, expect_grounded?)  expect_grounded False => should abstain
QS = [
    ("home", "en", "What is Skills4Future?", True),
    ("internship", "en", "Which internship teaches Forest Fire Detection?", True),
    ("internship", "en", "What projects are available in Internship 5?", True),
    ("submission", "en", "What GitHub submission is required?", True),
    ("fdp", "en", "What is the Faculty Development Program?", True),
    ("events", "en", "What is the Regional Showcase?", True),
    ("faqs", "en", "Will I receive a certificate?", True),
    ("impact", "en", "Are there student impact stories?", True),
    ("partners", "en", "Who are the program partners?", True),
    ("statistics", "en", "What is the beneficiary coverage of the program?", True),
    ("capstone", "en", "What are capstone project stories?", True),
    ("multilingual", "hi", "स्किल्स4फ्यूचर क्या है?", True),
    ("multilingual", "hi", "फॉरेस्ट फायर डिटेक्शन किस इंटर्नशिप में उपलब्ध है?", True),
    ("multilingual", "gu", "સ્કિલ્સ4ફ્યુચર શું છે?", True),
    ("multilingual", "gu", "ઇન્ટર્નશિપમાં કયા પ્રોજેક્ટ છે?", True),
    ("multilingual", "hi", "AI internship kya hai?", True),
    ("multilingual", "hi", "Internship 3 weekly tasks kya hain?", True),
    ("multilingual", "gu", "Skills4Future shu chhe?", True),
    ("out_of_scope", "en", "What is the price of a Tesla Model 3?", False),
    ("out_of_scope", "en", "Who won the 2024 football world cup?", False),
    ("not_in_kb", "en", "What is the Student Development Program?", False),
]


async def main() -> None:
    sm = get_sessionmaker()
    async with sm() as session:
        kb_id = (
            await session.execute(
                select(KnowledgeBaseVersion.id).where(KnowledgeBaseVersion.is_active.is_(True))
            )
        ).scalar_one()
        active_docs = {
            d
            for (d,) in (
                await session.execute(
                    select(DocumentVersion.document_id).where(
                        DocumentVersion.kb_version_id == kb_id
                    )
                )
            ).all()
        }
        titles = dict((await session.execute(select(Document.id, Document.title))).all())
        chunk_doc = dict((await session.execute(select(Chunk.id, Chunk.document_id))).all())

    async with httpx.AsyncClient(timeout=120) as cx:
        tok = (await cx.post(f"{API}/auth/login", json=CRED)).json()["access_token"]
        H = {"Authorization": f"Bearer {tok}"}

        grounded = abstained = 0
        cite_total = cite_valid = 0
        lat, rows = [], []
        for tag, lang, q, expect in QS:
            t0 = time.perf_counter()
            r = await cx.post(
                f"{API}/chat",
                headers=headers,
                json={"content": q, "language": lang, "client_message_id": uuid.uuid4().hex},
            )
            ms = (time.perf_counter() - t0) * 1000
            lat.append(ms)
            d = r.json()
            if "outcome" not in d:
                rows.append((tag, lang, q, "ERROR", 0, 0, ms, str(d)[:60]))
                continue
            out, conf = d["outcome"], d.get("confidence", 0.0)
            cits = d.get("citations", [])
            # ---- citation validation ----
            bad = []
            for c in cits:
                cite_total += 1
                cid, did = uuid.UUID(c["chunk_id"]), uuid.UUID(c["document_id"])
                ok = (
                    (chunk_doc.get(cid) == did)
                    and (did in active_docs)
                    and uuid.UUID(c["kb_version_id"]) == kb_id
                )
                if ok:
                    cite_valid += 1
                else:
                    bad.append(str(cid)[:8])
            if out == "answered":
                grounded += 1
            elif out in ("abstained", "refused"):
                abstained += 1
            ok_flag = "OK" if ((out == "answered") == expect) else "MISMATCH"
            rows.append(
                (
                    tag,
                    lang,
                    q,
                    out,
                    round(conf, 3),
                    len(cits),
                    ms,
                    ok_flag + (f" bad_cites={bad}" if bad else ""),
                )
            )

        n = len(QS)
        print(f"active KB={kb_id}\n")
        print(f"{'tag':13}{'lg':4}{'outcome':11}{'conf':>7}{'cites':>6}{'ms':>7}  check")
        for tag, lang, q, out, conf, nc, ms, flag in rows:
            print(f"{tag:13}{lang:4}{out:11}{conf:>7}{nc:>6}{ms:>7.0f}  {flag}")
            print(f"     Q: {q[:74]}")
        exp_ground = sum(1 for *_x, e in QS if e)
        exp_abst = n - exp_ground
        print(f"\n=== GENERATION METRICS (n={n}) ===")
        print(f"  answered (grounded): {grounded}/{exp_ground} expected-grounded")
        print(f"  abstained/refused  : {abstained}/{exp_abst} expected-abstain")
        print(
            f"  grounded %         : {grounded/n*100:.1f}%   abstention %: {abstained/n*100:.1f}%"
        )
        print(
            f"  citations returned : {cite_total}   VALID: {cite_valid}  "
            f"({cite_valid/cite_total*100 if cite_total else 0:.1f}%)  broken/hallucinated: {cite_total-cite_valid}"
        )
        print(
            f"  end-to-end latency : avg={sum(lat)/len(lat):.0f} ms  min={min(lat):.0f}  max={max(lat):.0f}"
        )


if __name__ == "__main__":
    asyncio.run(main())
