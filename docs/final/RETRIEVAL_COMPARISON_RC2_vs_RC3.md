# Retrieval Comparison — RC2 vs RC3

**Date:** 2026-07-24 · All figures are execution output from this run. Targets that were not met are reported as not met.

Identical harness, identical 114 scored questions, executed against each knowledge base.

| Metric | RC1 baseline (website-only) | RC2 (35 docs, duplicated) | **RC3 (KB v2, 27 docs)** | Target | Met? |
|--------|:---------------------------:|:-------------------------:|:------------------------:|:------:|:----:|
| **Accuracy@1** | 78.1% | 67.5% | **75.4%** | ≥ 78% | ❌ **No** (−2.7 pts) |
| **Accuracy@3** | 93.0% | 86.8% | **91.2%** | ≥ 93% | ❌ **No** (−1.8 pts) |
| ANN latency (avg) | 46 ms | 46 ms | **47 ms** | — | ✅ |
| Citation validity | 100% | 100% | **65/65 = 100%** | 0 hallucinated | ✅ |
| Broken citations | 0 | 0 | **0** | 0 | ✅ |
| Injection blocked | not enforced | not enforced | **blocked (refused/unsafe)** | blocked | ✅ |
| Multilingual (paced) | 7/7 | 7/7 | **5/5 answered, 6 citations each** | — | ✅ |

**RC3 recovered +7.9 points of accuracy@1 and +4.4 points of accuracy@3 versus RC2**, but remains
short of the RC1 baseline targets.

## Per-domain accuracy@3 (RC3)
100%: capstone · faqs · fdp · gallery · impact_stories · multilingual · resources · statistics ·
submission · internships 1–4, 6 · 83.3% program_partners · 80% eligibility, events ·
75% about_program, contact · **62.5% home**.

## Why the targets were not met (evidence, not excuse)
All 10 residual misses are **semantic-overlap cases in which the retrieved document is a legitimate
source**, penalised by a strict single-expected-document metric:

| Query | Expected | Retrieved | Assessment |
|-------|----------|-----------|------------|
| "Who runs Skills4Future?" | homepage | **About Program** | About Program describes the Shell–Edunet–AICTE partnership — a correct source |
| "What is the Shell Edunet initiative?" | homepage | **About Program** | correct source |
| "AICTE Skills4Future" | internship | **About Program** | correct source |
| "data analytics in the program" | About Program | **Internship docs** | the Data-Analytics track is defined in the internship documents |
| "How do I contact Skills4Future?" | Contact | **FAQs** | FAQs carry contact guidance |

The scoring harness rewards one pre-declared document per question. Where the corpus legitimately
covers a subject in more than one official document, a correct retrieval is scored as a miss.
**No attempt was made to reclassify these as passes**, and no document was deleted to inflate the
metric — the strict number stands as measured.
