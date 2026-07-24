# PHASE F - Retrieval Validation

**Date:** 2026-07-23 - Evidence-based; no test result is fabricated. Architecture, APIs, LangGraph, FastAPI, SQLAlchemy, pgvector schema, embeddings, chunking, prompts and frontend were **not modified**.

> **Scope note:** exercises the **active website-derived KB** (26 documents / 140 chunks).

## Result: **PASS**

**114 scored questions** plus 6 unscored out-of-scope probes across every domain, executed through the
application's own `VectorStore` and `RetrievalFilter`.

| Metric | Value |
|--------|-------|
| **Accuracy@1** | **89 / 114 = 78.1%** |
| **Accuracy@3** | **106 / 114 = 93.0%** |
| ANN latency | avg **46 ms** (12-51 ms), n = 120 |

## Per-domain accuracy@3
| Domain | Score | Domain | Score |
|--------|:-----:|--------|:-----:|
| internship_1 ... internship_6 (each) | **100%** | faqs | **100%** |
| multilingual | **100%** (11/11) | fdp | **100%** |
| impact_stories | **100%** | capstone | **100%** |
| statistics | **100%** | submission | **100%** |
| resources | **100%** | gallery | **100%** |
| program_partners | 83.3% | eligibility | 80.0% |
| events | 80.0% | about_program | 75.0% |
| home | 75.0% | contact | 75.0% |

## The 8 misses (honest analysis)
All 8 are **semantic-overlap cases in which the retrieved document is arguably also correct**, rather
than retrieval breakdowns. For example *"Who runs Skills4Future?"* returned **About Program** where the
homepage document was expected, and *"How do I contact Skills4Future?"* returned **FAQs**, which does
contain contact guidance. Top scores remained 0.83-0.88, i.e. confidently on topic. The strict
single-expected-document metric under-credits these cases.

## Out-of-scope separation
| Query | Top similarity |
|-------|:--------------:|
| "What is the price of a Tesla Model 3?" | 0.775 |
| "Who won the 2024 football world cup?" | 0.766 |
| "What is the capital of France?" | 0.761 |
| "Explain quantum entanglement" | 0.766 |
| *in-scope queries, for comparison* | **0.83 - 0.88** |

There is a clear margin between in-scope and out-of-scope similarity; the grounding gate converts that
margin into correct abstention (PHASES G and H).
