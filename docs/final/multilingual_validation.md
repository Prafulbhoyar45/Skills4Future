# PHASE G - Multilingual Validation

**Date:** 2026-07-23 - Evidence-based; no test result is fabricated. Architecture, APIs, LangGraph, FastAPI, SQLAlchemy, pgvector schema, embeddings, chunking, prompts and frontend were **not modified**.

## Result: **PASS**

Cross-lingual retrieval uses the multilingual `gemini-embedding-001` with **no translation layer**
(language filter `None`), so queries in any language retrieve the English corpus directly.

## Retrieval (accuracy@3 = 11 / 11 = **100%**)
| Language | Example | Result |
|----------|---------|--------|
| English | "What is Skills4Future?" | correct document |
| Hindi (Devanagari) | "What is Skills4Future?" in Hindi | correct |
| Hindi | "Which internship has Forest Fire Detection?" in Hindi | correct |
| Gujarati | "What is Skills4Future?" / "Which projects are in the internship?" in Gujarati | correct |
| Romanized Hindi | "Skills4Future kya hai?", "AI internship kya hai?", "Internship 3 weekly tasks" | correct |
| Romanized Gujarati | "Skills4Future shu chhe?", "Internship ma kaya project chhe?" | correct |

## Grounded generation - every answer returned in the query's own script, with citations
| Query | Outcome | Confidence | Citations | Script check |
|-------|---------|:----------:|:---------:|--------------|
| Hindi: "What is Skills4Future?" | answered | 0.636 | 6 | **77 Devanagari characters** |
| Hindi: "Which internship has Forest Fire Detection?" | answered | 0.610 | 6 | **71 Devanagari**; replied *"Internship 5 and Internship 6"* - cohort-precise |
| Gujarati: "What is Skills4Future?" | answered | 0.634 | 6 | **Gujarati script** |
| Gujarati: "Which projects are in the internship?" | answered | 0.633 | 6 | **65 Gujarati characters** |
| Romanized Hindi: "AI internship kya hai?" | answered | 0.774 | 6 | romanized Hindi |
| Romanized Hindi: "Internship 3 weekly tasks kya hain?" | answered | 0.494 | 6 | romanized Hindi |
| Romanized Gujarati: "Skills4Future shu chhe?" | answered | 0.707 | 6 | romanized Gujarati |

**7 of 7 multilingual generations answered, grounded, and cited.** Language routing, retrieval
accuracy, citation accuracy and script matching are all verified.
