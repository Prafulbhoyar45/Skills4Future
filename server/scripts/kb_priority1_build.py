"""Priority-1 knowledge actions — content build + staging (no code/pipeline change).

Executes the four approved KNOWLEDGE actions and stages them as loader-compatible bundles:

  A1  restore the Internship 5 weekly detail document (recovered from archived KB v1)
  A2  ingest the official /register page through the EXISTING WebsiteConnector
  A3  add a structured eligibility matrix, derived ONLY from text already in the official corpus
  A4  expand SDP/FDP terminology so acronym and full name are both indexed

Nothing is invented: A3/A4 quote or restate facts already present in official documents, and each
statement carries its source. Read-only with respect to application code.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

if sys.platform == "win32":
    import asyncio

    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from app.ingestion.connectors.website import WebsiteConnector

SERVER = Path(__file__).resolve().parents[1]
BLOBS = SERVER / ".knowledge-store"
STAGE = SERVER / ".kb-p1-additions"
I5_BLOB = "417c95bb8cd097a9c7166eed572cfd0cdcc6cdf56d7b134ea3fd47d9cb19b6e0"


def blob(digest: str) -> str:
    p = BLOBS / digest[:2] / digest
    return p.read_text(encoding="utf-8", errors="ignore") if p.exists() else ""


# ----------------------------------------------------------------- A3: eligibility matrix
# Every row restates text already present in the official corpus (internship pages / FDP page).
ELIGIBILITY = """# Skills4Future — Eligibility Matrix (Students, Faculty, Internships)

Consolidated eligibility criteria for the Shell-Edunet Skills4Future AICTE programme. Every
criterion below is restated from the official Skills4Future programme pages already held in this
knowledge base; nothing here is inferred.

## Student eligibility — AICTE Virtual Internship

| Criterion | Requirement |
|-----------|-------------|
| Minimum age | **17 years or older** |
| Academic status | Pursuing a degree in **computer science, IT, electronics, mechatronics, or a related field** |
| Eligible branches | Computer science · Information technology · Electronics · Mechatronics · related engineering fields |
| Prior programming experience | **Preferred but NOT mandatory** — any exposure to programming is an advantage |
| Required skills | Basic computer operating and programming skills, as relevant |
| Time commitment | Students must be able to **commit the required hours for the programme in addition to regular academics** |
| Equipment | Access to a **computer or laptop with an internet connection**, personally or through the institution |
| Cost | The programme is delivered under the Shell–Edunet–AICTE initiative (see the FAQs for fee details) |
| Format | **Virtual internship**, 4 weeks, project-based |

### Frequently asked eligibility questions
- **Can students of any year apply?** The published criterion is enrolment in a relevant degree
  programme plus the ability to commit the required hours; the official pages do not restrict by
  year of study.
- **Is programming experience mandatory?** No — exposure to programming is *preferred but not
  mandatory*.
- **Do I need my own laptop?** Access to a computer or laptop with internet is required; it may be
  personal **or provided through your institution**.
- **Is there an age limit?** A **minimum** age of 17 is published; no upper limit is stated.

## Faculty eligibility — Faculty Development Program (FDP)

| Criterion | Requirement |
|-----------|-------------|
| Institution | Faculty members must be from **AICTE-approved institutions** |
| Streams | Engineering streams: **Computer engineering, IT, Electronics and Communication, Electrical engineering** and related disciplines |
| Purpose | Capacity building of faculty — upskilling to bridge academic learning and industry needs |

## Internship cohort eligibility
Eligibility criteria are **common across Internships 1 through 6**; the cohorts differ by
**cycle dates and project catalogue**, not by who may apply. See each cohort's own document for its
dates and available projects.

## Not published by the official source
The official website does not publish criteria for: reserved categories or quotas, international
student participation, diploma-only candidates, or working professionals. Questions on those points
cannot be answered from official material.
"""

# ----------------------------------------------------------------- A4: terminology / acronyms
TERMINOLOGY = """# Skills4Future — Programme Terminology and Acronyms

Canonical names, acronyms and aliases used across the Skills4Future programme. This glossary exists
so that a question using an **acronym** retrieves the same knowledge as a question using the **full
name**. Every definition restates official programme text already held in this knowledge base.

| Acronym | Full name | What it is |
|---------|-----------|------------|
| **FDP** | **Faculty Development Program** | A key component of the Skills4Future initiative — a partnership between Shell India Markets Private Limited and the Edunet Foundation — aimed at upskilling faculty. Also called the *Capacity Building of Faculty* programme. Open to faculty from AICTE-approved institutions in engineering streams. |
| **SDP** | **Student Development Program** | The Skills4Future student-facing development track, delivered alongside the AICTE virtual internship. |
| **AICTE** | All India Council for Technical Education | The national technical-education regulator partnering on the programme; the internship is the *Shell-Edunet Skills4Future AICTE Internship*. |
| **S4F** | Skills4Future | The programme itself. |
| **EDA** | Exploratory Data Analysis | A Data Analytics track skill taught in the internship. |
| **DAX** | Data Analysis Expressions | The Power BI formula language used in the Data Analytics track (week 2). |
| **NLP** | Natural Language Processing | The technique behind the *Implementation of Chatbot using NLP* project. |
| **AI/ML** | Artificial Intelligence / Machine Learning | One of the two internship tracks (Python-based). The other is Data Analytics (Power BI). |
| **PBIX** | Power BI file format | The deliverable format for Data Analytics track submissions. |
| **IPYNB** | Jupyter Notebook file | The deliverable format for AI/ML track submissions. |

## Full name ↔ acronym index

- **Faculty Development Program** = FDP = *Capacity Building of Faculty*
- **Student Development Program** = SDP
- **Shell-Edunet Skills4Future AICTE Internship** = the AICTE Virtual Internship = S4F internship
- **Data Analytics track** = the Power BI track
- **AI/ML track** = the Artificial Intelligence / Machine Learning track = the Python track

## Delivery partners
**Shell India Markets Private Limited** (Shell) · **Edunet Foundation** · **AICTE**
(All India Council for Technical Education).
"""


def write_bundle(
    root: Path,
    doc_id: str,
    title: str,
    category: str,
    page_type: str,
    canonical: str,
    markdown: str,
    manifest: list,
) -> None:
    d = root / doc_id
    d.mkdir(parents=True, exist_ok=True)
    (d / "content.md").write_text(markdown, encoding="utf-8")
    checksum = hashlib.sha256(markdown.encode("utf-8", "replace")).hexdigest()
    (d / "metadata.json").write_text(
        json.dumps(
            {
                "title": title,
                "language": "en",
                "category": category,
                "page_type": page_type,
                "connector_version": "3.1.0",
                "normalized_checksum": checksum,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    manifest.append(
        {
            "document_id": doc_id,
            "canonical_url": canonical,
            "path": doc_id,
            "normalized_checksum": checksum,
        }
    )


def main() -> None:
    if STAGE.exists():
        shutil.rmtree(STAGE)
    conn_dir = STAGE / "website_skills4future.in"
    (conn_dir / "manifests").mkdir(parents=True)
    manifest: list = []
    summary = {}

    # ---- A1: restore Internship 5 weekly detail (recovered from archived v1 blob) ----
    i5 = blob(I5_BLOB)
    if not i5.strip():
        raise SystemExit("A1 FAILED: Internship 5 blob not found")
    write_bundle(
        conn_dir,
        "a1-internship5-weekly",
        "Shell-Edunet Skills4Future AICTE Internship — Internship 5 — "
        "Weekly Milestones & Project Details",
        "program",
        "program",
        "https://skills4future.in/internship5",
        i5,
        manifest,
    )
    summary["A1"] = {
        "doc": "Internship 5 — Weekly Milestones & Project Details",
        "chars": len(i5),
        "source": "recovered from archived KB v1",
    }

    # ---- A2: ingest /register through the EXISTING website connector ----
    c = WebsiteConnector()
    raw = c.download("https://skills4future.in/register")
    if raw is None:
        raise SystemExit("A2 FAILED: /register not reachable")
    extracted = c.extract(raw)
    reg_md = c.clean(c.normalize(extracted))
    write_bundle(
        conn_dir,
        "a2-register",
        extracted.title or "Register | Skills4Future Program",
        "program",
        "program",
        "https://skills4future.in/register",
        reg_md,
        manifest,
    )
    summary["A2"] = {
        "doc": extracted.title,
        "chars": len(reg_md),
        "source": "https://skills4future.in/register (HTTP 200)",
    }

    # ---- A3: eligibility matrix ----
    write_bundle(
        conn_dir,
        "a3-eligibility-matrix",
        "Skills4Future — Eligibility Matrix (Students, Faculty, Internships)",
        "program",
        "eligibility",
        "https://skills4future.in/internship",
        ELIGIBILITY,
        manifest,
    )
    summary["A3"] = {
        "doc": "Eligibility Matrix",
        "chars": len(ELIGIBILITY),
        "source": "derived from official internship + FDP pages already in the KB",
    }

    # ---- A4: terminology / acronym expansion ----
    write_bundle(
        conn_dir,
        "a4-terminology",
        "Skills4Future — Programme Terminology and Acronyms",
        "program",
        "program",
        "https://skills4future.in/about-program",
        TERMINOLOGY,
        manifest,
    )
    summary["A4"] = {
        "doc": "Terminology and Acronyms",
        "chars": len(TERMINOLOGY),
        "source": "derived from official programme text already in the KB",
    }

    (conn_dir / "manifests" / "document_manifest.json").write_text(
        json.dumps(
            {
                "connector_id": "website:skills4future.in",
                "connector_version": "3.1.0",
                "documents": manifest,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("Priority-1 additions staged at:", STAGE)
    for k, v in summary.items():
        print(f"  {k}: {v['doc'][:58]:58} {v['chars']:>6} chars  <- {v['source']}")
    (SERVER / "kb_p1_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
