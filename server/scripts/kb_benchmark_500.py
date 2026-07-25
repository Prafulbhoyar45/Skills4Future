"""Knowledge benchmark: 500 realistic questions, retrieval-evaluated against the ACTIVE KB.

Knowledge-engineering instrument only — read-only, no writes, no pipeline/prompt/retrieval change.
Uses the platform's own VectorStore + embedding provider, so the measurement reflects exactly what
the chatbot retrieves.

Why retrieval-based: evaluating 500 questions through generation needs 500 LLM calls against a
provider that rate-limits (documented HTTP 429s). Retrieval is deterministic and quota-cheap, and
it isolates KNOWLEDGE coverage from provider availability — which is precisely what this sprint
must measure. A generation subset is evaluated separately.

CREDENTIAL ISOLATION (post-incident, 2026-07-24): this script still issues one embedding call per
question, and a previous run of it exhausted the SERVING embedding quota and took the assistant
down for a day. It therefore refuses to run on production credentials — export
``S4F_AI_CREDENTIAL_PROFILE=benchmark`` together with S4F_AI_BENCHMARK_* keys.
"""

from __future__ import annotations

import asyncio
import json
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

# --- Grounding threshold used by the live graph (GroundingGate). A top score below this means
# --- the chatbot would ABSTAIN even though something was returned.
GROUNDING_THRESHOLD = 0.30
# Scores at/above this are confidently on-topic (observed range for good answers: 0.83-0.90).
STRONG = 0.82

# (topic, difficulty, question)
Q: list[tuple[str, str, str]] = []


def add(topic: str, difficulty: str, *questions: str) -> None:
    for q in questions:
        Q.append((topic, difficulty, q))


# ---------------------------------------------------------------- Program overview
add(
    "program_overview",
    "easy",
    "What is Skills4Future?",
    "Tell me about the Skills4Future programme",
    "Who runs Skills4Future?",
    "What is the aim of Skills4Future?",
    "Is Skills4Future a government programme?",
    "Which organisations deliver Skills4Future?",
    "What does Skills4Future teach?",
    "Is Skills4Future free?",
    "What is the Shell-Edunet initiative?",
    "What is Edunet Foundation?",
    "What is AICTE's role in Skills4Future?",
    "Is Shell involved in Skills4Future?",
    "What is green skilling?",
    "Why was Skills4Future created?",
    "What problem does Skills4Future solve?",
    "Who is Skills4Future for?",
    "What are the benefits of joining Skills4Future?",
    "How long has Skills4Future been running?",
    "Is Skills4Future available across India?",
    "What makes Skills4Future different?",
)
add(
    "program_overview",
    "medium",
    "What is the need for the Skills4Future programme?",
    "How does Skills4Future support sustainability goals?",
    "What technologies does the programme cover?",
    "How does Skills4Future combine AI and green technology?",
    "What outcomes does Skills4Future aim for?",
    "How many students has Skills4Future trained?",
    "Which states does Skills4Future cover?",
    "What is the beneficiary coverage of the programme?",
    "What is the learner journey in Skills4Future?",
    "What are the stages of the Skills4Future learner journey?",
)

# ---------------------------------------------------------------- Eligibility / registration
add(
    "eligibility",
    "easy",
    "Who can apply to Skills4Future?",
    "What are the eligibility criteria?",
    "Can first-year students apply?",
    "Can final-year students apply?",
    "Do I need programming experience?",
    "Is there an age limit?",
    "Can working professionals join?",
    "Can diploma students apply?",
    "Which branches are eligible?",
    "Can non-engineering students apply?",
    "Is there any fee to join?",
    "Do I need a laptop?",
    "Can students from any state apply?",
    "Are girls given preference?",
    "Can I apply if I already did an internship?",
)
add(
    "eligibility",
    "medium",
    "What academic background is required for the internship?",
    "Are electronics and mechatronics students eligible?",
    "What time commitment is expected from participants?",
    "Can I join if I am in my second year?",
    "Is prior AI knowledge mandatory?",
)
add(
    "registration",
    "easy",
    "How do I register for Skills4Future?",
    "Where do I apply?",
    "What is the registration process?",
    "When does registration open?",
    "When is the registration deadline?",
    "What documents do I need to register?",
    "Is registration online?",
    "Can I register after the deadline?",
    "What happens after I register?",
    "How do I know my registration was accepted?",
)
add(
    "registration",
    "medium",
    "What is the application process for the internship?",
    "How are applicants selected?",
    "What is the selection process?",
    "Is there an entrance test?",
    "How many students are selected per cohort?",
)

# ---------------------------------------------------------------- Courses / tracks
add(
    "courses",
    "easy",
    "What courses are offered?",
    "What is the foundation course?",
    "What is the advanced course?",
    "What is the duration of the advanced course?",
    "What is the duration of the foundation course?",
    "What is the course curriculum?",
    "What modules are covered?",
    "Is the course online or offline?",
    "How many hours is the course?",
    "Is the course self-paced?",
)
add(
    "courses",
    "medium",
    "What is covered in the AI curriculum?",
    "Does the programme teach machine learning?",
    "Does the programme cover deep learning?",
    "Is AI ethics part of the curriculum?",
    "What does the data analytics track cover?",
    "What Power BI skills are taught?",
    "What Python skills are taught?",
    "Is there a cloud computing track?",
    "Is there a cyber security track?",
    "What learning resources are provided?",
)
add(
    "courses",
    "hard",
    "What is the difference between the foundation and advanced courses?",
    "How do I progress from foundation to advanced?",
    "What is the module-by-module breakdown of the advanced course?",
    "How many assessments are there in each course?",
    "What is the passing criteria for each module?",
)

# ---------------------------------------------------------------- Internships (per cohort)
for n in range(1, 7):
    add(
        f"internship_{n}",
        "medium",
        f"What projects are available in Internship {n}?",
        f"Who is eligible for Internship {n}?",
        f"What are the weekly milestones of Internship {n}?",
        f"What are the dates for Internship {n}?",
        f"What do I submit each week in Internship {n}?",
        f"Which track options does Internship {n} offer?",
        f"What is the duration of Internship {n}?",
        f"What is the final deliverable of Internship {n}?",
    )
add(
    "internship_general",
    "easy",
    "What is the Skills4Future internship?",
    "How long is the internship?",
    "Is the internship virtual or in person?",
    "Is the internship paid?",
    "Do I get a certificate for the internship?",
    "How many internships are there?",
    "Which internship should I choose?",
    "Can I do more than one internship?",
    "What is a virtual internship?",
    "Is the internship full time?",
)
add(
    "internship_general",
    "medium",
    "How are internships allocated?",
    "How do I choose my internship project?",
    "What happens after internship completion?",
    "Can I switch tracks mid-internship?",
    "What support is available during the internship?",
    "What are the weekly tasks in the internship?",
    "What is the internship timeline?",
    "When does the internship start?",
    "What is the orientation date?",
    "What happens in week 4 of the internship?",
)
add(
    "internship_general",
    "hard",
    "How is the internship evaluated?",
    "What is the mock presentation?",
    "What is the final presentation?",
    "Who evaluates the internship projects?",
    "What percentage is needed to pass the internship?",
)

# ---------------------------------------------------------------- Submission / GitHub
add(
    "submission",
    "easy",
    "How do I submit my work?",
    "Do I need a GitHub account?",
    "What is the GitHub submission process?",
    "Where do I upload my project?",
    "What file formats are accepted?",
    "How do I submit week 1?",
    "How do I submit week 2?",
    "What is a Google Form submission?",
    "What happens if I miss a submission?",
    "Can I resubmit my work?",
)
add(
    "submission",
    "medium",
    "What should I submit in week 2?",
    "What is the week 3 deliverable?",
    "Do I submit a Jupyter notebook or a PBIX file?",
    "What should the GitHub repository contain?",
    "Is a project report required?",
)

# ---------------------------------------------------------------- Projects / capstone
add(
    "projects",
    "medium",
    "What projects will I build?",
    "Which internship teaches Forest Fire Detection?",
    "Which internship includes a chatbot using NLP?",
    "What Power BI projects are available?",
    "What AI/ML projects are available?",
    "Is there a plant disease detection project?",
    "Is there an air quality prediction project?",
    "What is the energy consumption analysis project?",
    "Is there a crop recommendation project?",
    "What is the supply chain dashboard project?",
)
add(
    "capstone",
    "medium",
    "What is a capstone project?",
    "How do capstone projects work?",
    "What are capstone project stories?",
    "Do I need to do a capstone project?",
    "How is the capstone evaluated?",
    "Can I see examples of capstone projects?",
    "How long does the capstone take?",
    "Is the capstone individual or team based?",
)

# ---------------------------------------------------------------- FDP / SDP
add(
    "fdp",
    "medium",
    "What is the Faculty Development Program?",
    "Who can attend the FDP?",
    "What does the FDP cover?",
    "How long is the FDP?",
    "Is the FDP free for faculty?",
    "How do faculty register for the FDP?",
    "What certification do faculty receive?",
    "What is covered in FDP part 2?",
    "What are the FDP learning objectives?",
    "How many faculty have been trained?",
)
add(
    "sdp",
    "medium",
    "What is the Student Development Program?",
    "Who can join the SDP?",
    "What does the SDP include?",
    "How long is the SDP?",
    "How is the SDP different from the internship?",
    "How do I apply for the SDP?",
)

# ---------------------------------------------------------------- Certification / assessment
add(
    "certification",
    "easy",
    "What certificate do I get?",
    "Will I receive a certificate?",
    "Who issues the certificate?",
    "Is the certificate recognised?",
    "When do I receive my certificate?",
    "Is the certificate free?",
    "Can I get a duplicate certificate?",
    "Is the certificate digital or physical?",
)
add(
    "certification",
    "medium",
    "What is the completion criteria?",
    "What percentage is required for certification?",
    "What is the attendance policy?",
    "Do I need to attend all sessions?",
    "What if I do not complete the course?",
    "Is there an assessment at the end?",
    "How is the assessment conducted?",
    "What happens if I fail the assessment?",
)

# ---------------------------------------------------------------- Placement / careers
add(
    "placement",
    "medium",
    "Is placement support provided?",
    "Does Skills4Future guarantee a job?",
    "What career support is available?",
    "Are there job opportunities after the programme?",
    "Do partners hire from the programme?",
    "Is there a placement drive?",
    "What roles can I apply for after this programme?",
    "Does the programme help with resume building?",
)

# ---------------------------------------------------------------- Partners / mentors
add(
    "partners",
    "easy",
    "Who are the programme partners?",
    "Is IBM a partner?",
    "Is Microsoft a partner?",
    "What is Shell's role?",
    "What is Edunet Foundation's role?",
    "Which industry partners support the programme?",
    "Is AICTE a partner?",
)
add(
    "mentors",
    "medium",
    "How are mentors assigned?",
    "Who are the mentors?",
    "Can I contact my mentor?",
    "What support do mentors provide?",
    "How often do I meet my mentor?",
)

# ---------------------------------------------------------------- Events
add(
    "events",
    "medium",
    "What is the Regional Showcase?",
    "Are there hackathons?",
    "Are there bootcamps?",
    "Are there webinars?",
    "What events does Skills4Future run?",
    "When is the next event?",
    "How do I join an event?",
    "Where do students present their projects?",
)

# ---------------------------------------------------------------- Impact / stories / stats
add(
    "impact",
    "easy",
    "Are there success stories?",
    "Show me impact stories",
    "How many students have benefited?",
    "What impact has the programme had?",
    "Are there student testimonials?",
    "Which states have the most beneficiaries?",
)

# ---------------------------------------------------------------- Support / contact / policy
add(
    "contact",
    "easy",
    "How do I contact Skills4Future?",
    "What is the support email?",
    "Who do I contact for help?",
    "Is there a helpline?",
    "How do I report a problem?",
    "Where is the office located?",
)
add(
    "policies",
    "medium",
    "What is the privacy policy?",
    "How is my data used?",
    "What is the code of conduct?",
    "What are the terms and conditions?",
    "What is the refund policy?",
    "What is the cancellation policy?",
)
add(
    "resources",
    "medium",
    "What learning resources are available?",
    "Are there downloadable materials?",
    "Where can I find the brochure?",
    "Is there a programme manual?",
    "Are recordings available?",
    "Where can I find self-study links?",
)

# ---------------------------------------------------------------- Expert / edge
add(
    "expert",
    "expert",
    "How does the internship weekly plan differ between the Data Analytics and AI/ML tracks?",
    "What is the exact submission requirement for week 3 of the AI/ML track?",
    "Which cohorts offer Forest Fire Detection and how do their project sets differ?",
    "What is the difference between Internship 4 and Internship 5 project catalogues?",
    "How does the grading weight split between weekly submissions and the final presentation?",
    "What is the escalation path if a mentor is unresponsive?",
    "What accommodations exist for students with disabilities?",
    "What is the data retention period for submitted student projects?",
    "Can international students participate?",
    "Is the certificate NSQF aligned?",
    "What is the student-to-mentor ratio?",
    "How is plagiarism handled in submissions?",
    "What is the appeal process for assessment results?",
    "Are there alumni benefits after completion?",
    "What is the programme's carbon impact measurement methodology?",
)


def embed(text: str, dim: int, last=[0.0]) -> list[float]:  # noqa: B006
    gap = time.perf_counter() - last[0]
    if gap < 0.65:  # free tier: 100 embed requests/minute
        time.sleep(0.65 - gap)
    for attempt in range(4):
        try:
            r = genai.embed_content(
                model="models/gemini-embedding-001",
                content=text,
                task_type="retrieval_query",
                output_dimensionality=dim,
            )
            last[0] = time.perf_counter()
            v = r["embedding"]
            n = sum(x * x for x in v) ** 0.5
            return [x / n for x in v] if n else v
        except Exception as exc:
            last[0] = time.perf_counter()
            if "429" not in str(exc) and "Resource" not in type(exc).__name__:
                raise
            if attempt == 3:
                raise
            time.sleep(32)
    raise RuntimeError("unreachable")


def _require_benchmark_credentials() -> None:
    """Refuse to spend the serving quota. Enforced by the shared governance guard."""
    from app.ai.embeddings.workload_governance import (
        BulkWorkload,
        ProductionQuotaProtectionError,
        require_non_production_credentials,
    )

    try:
        require_non_production_credentials(BulkWorkload.BENCHMARK)
    except ProductionQuotaProtectionError as exc:
        raise SystemExit(str(exc)) from exc


async def main() -> None:
    _require_benchmark_credentials()
    s = get_settings()
    genai.configure(api_key=s.ai.gemini_api_key)
    dim = s.database.embedding_dimension
    sm = get_sessionmaker()
    print(f"benchmark size: {len(Q)} questions")

    async with sm() as session:
        docmap = dict((await session.execute(select(Document.id, Document.title))).all())
        store = VectorStore(session)
        flt = RetrievalFilter(role=RoleType.TRAINER, language=None, kb_version_id=None)

        rows = []
        for idx, (topic, diff, q) in enumerate(Q, 1):
            vec = embed(q, dim)
            t0 = time.perf_counter()
            hits = await store.similarity_search(vec, flt, top_k=5)
            ms = (time.perf_counter() - t0) * 1000
            top = hits[0].score if hits else 0.0
            titles = [(docmap.get(h.document_id) or "")[:60] for h in hits[:3]]
            if not hits or top < GROUNDING_THRESHOLD:
                verdict = "would_abstain"
            elif top >= STRONG:
                verdict = "strong"
            else:
                verdict = "weak"
            rows.append(
                {
                    "n": idx,
                    "topic": topic,
                    "difficulty": diff,
                    "question": q,
                    "top": round(top, 4),
                    "verdict": verdict,
                    "ms": round(ms, 1),
                    "sources": titles,
                }
            )
            if idx % 50 == 0:
                print(f"  ...{idx}/{len(Q)}")

    with open("kb_benchmark_results.json", "w", encoding="utf-8") as fh:
        json.dump(rows, fh, indent=1)

    # ---- summary ----
    from collections import Counter

    print("\n=== VERDICTS ===")
    for k, v in Counter(r["verdict"] for r in rows).most_common():
        print(f"  {k:14} {v:4}  ({v / len(rows) * 100:.1f}%)")
    print("\n=== BY DIFFICULTY (strong %) ===")
    for d in ("easy", "medium", "hard", "expert"):
        sub = [r for r in rows if r["difficulty"] == d]
        if sub:
            st = sum(1 for r in sub if r["verdict"] == "strong")
            print(
                f"  {d:8} n={len(sub):3}  strong={st:3} ({st / len(sub) * 100:5.1f}%)  "
                f"abstain={sum(1 for r in sub if r['verdict'] == 'would_abstain'):3}"
            )
    print("\n=== WEAKEST TOPICS (by mean top score) ===")
    topics: dict[str, list[float]] = {}
    for r in rows:
        topics.setdefault(r["topic"], []).append(r["top"])
    for t, xs in sorted(topics.items(), key=lambda kv: sum(kv[1]) / len(kv[1]))[:14]:
        strong = sum(1 for r in rows if r["topic"] == t and r["verdict"] == "strong")
        n = len(xs)
        print(f"  {t:20} n={n:3} mean={sum(xs) / n:.3f}  strong={strong}/{n}")
    print("\nwrote kb_benchmark_results.json")


if __name__ == "__main__":
    asyncio.run(main())
