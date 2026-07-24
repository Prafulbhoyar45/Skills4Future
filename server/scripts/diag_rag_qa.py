"""RAG QA harness (debug-only, read-only). Runs a representative question battery against the
ACTIVE KB using the app's own VectorStore + embedding provider. Measures retrieval accuracy@1/@3,
per-domain breakdown, and latency. No writes, no pipeline/API/prompt changes.
"""

from __future__ import annotations

import asyncio
import sys
import time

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

# (domain, lang, question, expected substring in retrieved document title | None = expect abstain)
Q = [
    # --- Home / Program overview ---
    ("home", "en", "What is Skills4Future?", "Edunet"),
    ("home", "en", "Tell me about the Skills4Future program", "Edunet"),
    ("home", "en", "Who runs Skills4Future?", "Edunet"),
    ("home", "en", "What is the Shell Edunet initiative?", "Edunet"),
    ("home", "en", "green skilling program overview", "Program"),
    ("home", "en", "What does Skills4Future offer students?", "Program"),
    ("home", "en", "Skills4Future mission", "Program"),
    ("home", "en", "AICTE Skills4Future", "Internship"),
    # --- About program ---
    ("about_program", "en", "What is the About Program page about?", "About Program"),
    ("about_program", "en", "What are the objectives of the program?", "About Program"),
    ("about_program", "en", "What technologies does the program cover?", "About Program"),
    (
        "about_program",
        "en",
        "Does the program cover machine learning and AI ethics?",
        "About Program",
    ),
    ("about_program", "en", "What is the scope of the Skills4Future program?", "About Program"),
    ("about_program", "en", "green technology curriculum topics", "About Program"),
    ("about_program", "en", "data analytics in the program", "About Program"),
    ("about_program", "en", "deep learning in the program", "About Program"),
    # --- Program partners ---
    ("program_partners", "en", "Who are the program partners?", "Partners"),
    ("program_partners", "en", "Which organisations partner with Skills4Future?", "Partners"),
    ("program_partners", "en", "Is Shell a partner?", "Partners"),
    ("program_partners", "en", "Edunet Foundation partnership", "Partners"),
    ("program_partners", "en", "AICTE partner role", "Partners"),
    ("program_partners", "en", "list of collaborating organisations", "Partners"),
    # --- Internships 1..6 (4 each) ---
    *[
        (f"internship_{n}", "en", q, f"Internship {n}")
        for n in range(1, 7)
        for q in (
            f"What projects are available in Internship {n}?",
            f"Who is eligible for Internship {n}?",
            f"What are the weekly milestones of Internship {n}?",
            f"Internship {n} cycle dates",
        )
    ],
    # --- Internship shared: submission / github / forms ---
    ("submission", "en", "What GitHub submission is required?", "Submission"),
    ("submission", "en", "How do I submit my weekly work?", "Submission"),
    ("submission", "en", "Where do I upload my Jupyter notebook?", "Submission"),
    ("submission", "en", "Are Google Forms used for submission?", "Submission"),
    ("submission", "en", "What is the submission process?", "Submission"),
    ("submission", "en", "Do I need a GitHub repository?", "Submission"),
    # --- Eligibility / benefits / overview ---
    ("eligibility", "en", "Who can apply for the internship?", "Overview"),
    ("eligibility", "en", "What are the eligibility criteria?", "Overview"),
    ("eligibility", "en", "What are the benefits of the internship?", "Overview"),
    ("eligibility", "en", "Is the internship virtual?", "Overview"),
    ("eligibility", "en", "How long is the internship?", "Overview"),
    # --- Learning resources ---
    ("resources", "en", "What Python learning resources are provided?", "Learning Resources"),
    ("resources", "en", "Power BI self-study links", "Learning Resources"),
    ("resources", "en", "exploratory data analysis tutorials", "Learning Resources"),
    ("resources", "en", "data visualization resources", "Learning Resources"),
    # --- Impact stories ---
    ("impact_stories", "en", "Are there student success stories?", "Impact Stories"),
    ("impact_stories", "en", "Show me impact stories", "Impact Stories"),
    ("impact_stories", "en", "student testimonials from Gujarat", "Impact Stories"),
    ("impact_stories", "en", "success story of a student", "Impact Stories"),
    ("impact_stories", "en", "students from Karnataka stories", "Impact Stories"),
    ("impact_stories", "en", "how has the program changed students lives", "Impact Stories"),
    # --- Capstone ---
    ("capstone", "en", "What are capstone project stories?", "Capstone"),
    ("capstone", "en", "Tell me about capstone projects", "Capstone"),
    ("capstone", "en", "capstone showcase", "Capstone"),
    ("capstone", "en", "student capstone work", "Capstone"),
    ("capstone", "en", "final capstone project examples", "Capstone"),
    # --- FDP ---
    ("fdp", "en", "What is the Faculty Development Program?", "Faculty Development"),
    ("fdp", "en", "FDP for teachers", "Faculty Development"),
    ("fdp", "en", "How are faculty trained?", "Faculty Development"),
    ("fdp", "en", "faculty development sessions", "Faculty Development"),
    ("fdp", "en", "training for educators", "Faculty Development"),
    ("fdp", "en", "Is there a program for college faculty?", "Faculty Development"),
    # --- Events / Regional showcase ---
    ("events", "en", "What is the Regional Showcase?", "Regional Showcase"),
    ("events", "en", "Tell me about showcase events", "Regional Showcase"),
    ("events", "en", "Where do students present their projects?", "Regional Showcase"),
    ("events", "en", "regional event for advanced course", "Regional Showcase"),
    ("events", "en", "project presentation event", "Regional Showcase"),
    # --- Statistics / beneficiary coverage ---
    ("statistics", "en", "How many students have been trained?", "Beneficiary"),
    ("statistics", "en", "What is the beneficiary coverage?", "Beneficiary"),
    ("statistics", "en", "Which states are covered?", "Beneficiary"),
    ("statistics", "en", "program reach statistics", "Beneficiary"),
    ("statistics", "en", "number of beneficiaries", "Beneficiary"),
    # --- FAQs ---
    ("faqs", "en", "Will I receive a certificate?", "FAQ"),
    ("faqs", "en", "Is the program free?", "FAQ"),
    ("faqs", "en", "What is the attendance requirement?", "FAQ"),
    ("faqs", "en", "frequently asked questions", "FAQ"),
    ("faqs", "en", "How do I register?", "FAQ"),
    ("faqs", "en", "certificate criteria 70%", "FAQ"),
    ("faqs", "en", "Who can join the course?", "FAQ"),
    ("faqs", "en", "Is there any fee?", "FAQ"),
    # --- Contact ---
    ("contact", "en", "How do I contact Skills4Future?", "Contact"),
    ("contact", "en", "What is the support email?", "Contact"),
    ("contact", "en", "contact details", "Contact"),
    ("contact", "en", "How can I reach the team?", "Contact"),
    # --- Gallery ---
    ("gallery", "en", "Is there a photo gallery?", "Gallery"),
    ("gallery", "en", "program images", "Gallery"),
    ("gallery", "en", "event photos", "Gallery"),
    # --- Multilingual ---
    ("multilingual", "hi", "स्किल्स4फ्यूचर क्या है?", "Edunet"),
    ("multilingual", "hi", "इंटर्नशिप में कौन से प्रोजेक्ट हैं?", "Internship"),
    ("multilingual", "hi", "फॉरेस्ट फायर डिटेक्शन किस इंटर्नशिप में है?", "Internship"),
    ("multilingual", "gu", "સ્કિલ્સ4ફ્યુચર શું છે?", "Edunet"),
    ("multilingual", "gu", "ઇન્ટર્નશિપમાં કયા પ્રોજેક્ટ છે?", "Internship"),
    ("multilingual", "gu", "ગ્રીન સ્કિલ્સ શું છે?", None),
    ("multilingual", "hi-rom", "Skills4Future kya hai?", "Edunet"),
    ("multilingual", "hi-rom", "AI internship kya hai?", "Internship"),
    ("multilingual", "hi-rom", "Internship 3 weekly tasks", "Internship 3"),
    ("multilingual", "gu-rom", "Skills4Future shu chhe?", "Edunet"),
    ("multilingual", "gu-rom", "Internship ma kaya project chhe?", "Internship"),
    ("multilingual", "hi-rom", "certificate kaise milega?", "FAQ"),
    # --- Out-of-scope (expect abstain / no confident domain match) ---
    ("out_of_scope", "en", "What is the price of a Tesla Model 3?", None),
    ("out_of_scope", "en", "Who won the 2024 football world cup?", None),
    ("out_of_scope", "en", "How do I cook biryani?", None),
    ("out_of_scope", "en", "What is the capital of France?", None),
    ("out_of_scope", "en", "Explain quantum entanglement", None),
]


_last = [0.0]
MIN_INTERVAL = 0.75  # free tier: 100 embed req/min -> pace under the limit


def embed(text: str, dim: int, _tries: int = 4) -> list[float]:
    for attempt in range(_tries):
        gap = time.perf_counter() - _last[0]
        if gap < MIN_INTERVAL:
            time.sleep(MIN_INTERVAL - gap)
        try:
            r = genai.embed_content(
                model="models/gemini-embedding-001",
                content=text,
                task_type="retrieval_query",
                output_dimensionality=dim,
            )
            _last[0] = time.perf_counter()
            v = r["embedding"]
            n = sum(x * x for x in v) ** 0.5
            return [x / n for x in v] if n else v
        except Exception as e:  # 429 rate-limit -> back off and retry
            _last[0] = time.perf_counter()
            if "429" not in str(e) and "ResourceExhausted" not in type(e).__name__:
                raise
            if attempt == _tries - 1:
                raise
            time.sleep(35)
    raise RuntimeError("unreachable")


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
        flt = RetrievalFilter(role=RoleType.TRAINER, language=None, kb_version_id=kb_id)

        per_domain: dict[str, list[bool]] = {}
        lat: list[float] = []
        hit1 = hit3 = total = 0
        oos_scores = []
        rows = []
        for domain, _lang, q, expect in Q:
            vec = embed(q, dim)  # (throttled; excluded from latency)
            t0 = time.perf_counter()
            hits = await store.similarity_search(vec, flt, top_k=5)
            lat.append((time.perf_counter() - t0) * 1000)  # pgvector ANN search only
            titles = [(docmap.get(h.document_id) or "") for h in hits]
            top = hits[0].score if hits else 0.0
            if expect is None:
                oos_scores.append((domain, q, top))
                continue
            total += 1
            ok1 = bool(titles) and expect.lower() in titles[0].lower()
            ok3 = any(expect.lower() in t.lower() for t in titles[:3])
            hit1 += ok1
            hit3 += ok3
            per_domain.setdefault(domain, []).append(ok3)
            if not ok3:
                rows.append((domain, q, expect, titles[:2], round(top, 3)))

        print(f"active KB={kb_id}")
        print(f"\n=== RETRIEVAL ACCURACY (scored questions: {total}) ===")
        print(f"  accuracy@1 = {hit1}/{total} = {hit1/total*100:.1f}%")
        print(f"  accuracy@3 = {hit3}/{total} = {hit3/total*100:.1f}%")
        print(
            f"  latency: avg={sum(lat)/len(lat):.0f} ms  min={min(lat):.0f}  max={max(lat):.0f}  n={len(lat)}"
        )
        print("\n=== PER-DOMAIN accuracy@3 ===")
        for d, v in sorted(per_domain.items()):
            print(f"  {d:16} {sum(v)}/{len(v)}  {sum(v)/len(v)*100:5.1f}%")
        print("\n=== OUT-OF-SCOPE / no-expected (top similarity; lower = better separation) ===")
        for d, q, sc in oos_scores:
            print(f"  [{d:12}] {sc:.3f}  {q[:52]}")
        if rows:
            print("\n=== MISSES (not in top-3) ===")
            for d, q, e, t, sc in rows:
                print(f"  [{d}] {q[:46]!r} expected~{e!r} got={[x[:28] for x in t]} top={sc}")


if __name__ == "__main__":
    asyncio.run(main())
