# End-to-End Runtime Trace — "What is Skills4Future?"

**Date:** 2026-07-24 · Captured by instrumenting every graph node and route in a single run.

> ## ⚠️ CORRECTION (same day, during resilience hardening)
>
> **The `ANSWERED` outcome in Trace B below was an artifact of the instrumentation, not the
> behaviour of production code.** The trace wrapped each graph node in an *unannotated*
> function. LangGraph coerces the state passed to a callable annotated `state: GraphState`
> down to that schema — and `_validation_pass` / `_answerable` were not declared in
> `GraphState`. The unannotated wrappers received the raw state and routed correctly;
> unwrapped production code read `None` and abstained **every time**.
>
> Measured A/B on identical calls: wrapped → `answered` ×3; unwrapped → `abstained
> (NO_CONTEXT)` ×3.
>
> The per-stage evidence in Trace B is still accurate (retrieval 20, rerank top 1.0,
> grounding passed, a correct grounded draft, 6 citations). Only the final outcome was
> wrong, and the defect it hid was severe: **the graph could never reach `output_answer`.**
>
> Fixed by declaring both keys in `GraphState`; production now answers unwrapped, 3/3, with
> 6 citations at confidence 0.935. See `PRODUCTION_RESILIENCE_REPORT.md` §1 and
> `tests/ai/test_graph_state_contract.py`.

Two traces are recorded, because they show different things:

* **Trace A — current production reality.** Real Gemini embedder. Fails at stage 2.
* **Trace B — pipeline proof.** Identical run with **only** the external Gemini API call replaced by
  a vector already stored in the database. Same embedding space, so cosine similarity stays valid;
  every other component is production code.

---

## Trace A — production as it stands (embedding quota exhausted)

```
providers: embedding=gemini/gemini-embedding-001   llm=grok/openai/gpt-oss-120b

[1] input                 PASS
[2] language_detection    PASS   language=en
[3] query_processing      PASS   injection screening clean
[4] embedding             FAIL   ResourceExhausted: 429 quota exceeded
                                 EmbedContentRequestsPerDayPerProjectPerModel-FreeTier, limit 1000
[5] retrieval             ABORT  ai.embedding.failed -> ai.retrieval.failed
                                 -> {candidates: [], abstention_reason: NO_CONTEXT}
[6] llm_generation        NOT REACHED
[7] abstain               PASS   canonical no-answer message, 0 citations, confidence 0.0
```

Latency 1.5–4.4 s, all of it retry/backoff against an exhausted quota.

---

## Trace B — the same query with only the embedding API substituted

```
providers: embedding=gemini (API SUBSTITUTED)   llm=grok/openai/gpt-oss-120b

[2] embedding              SUBSTITUTED  stored vector dim=1536  activeKB=500793a5
[4] retrieval          ->  candidates=20
[5] reranking          ->  reranked=6   top=1.0
        1.0000  '# Skills4Future Program | Edunet Foundation\n\n# What is Skills4Futu…'
        0.9417  'be held, and can session times be adjusted?\n\n#### 6. Is it possibl…'
        0.8713  '# Faculty Development Program | Skills4Future Program\n\nThe Faculty…'
[6] grounding          ->  grounding_passed=True  grounding_top_score=1.0
    ROUTE route_after_grounding      -> prompt_building
[7] llm_generation     ->  usage=Usage(tokens_in=1601, tokens_out=166)
                           provider=grok  model=openai/gpt-oss-120b
    response_validation ->  _validation_pass=True  faithfulness_support=0.837
    ROUTE route_after_validation     -> citation_generation
[8] citation_generation ->  citations=6
    confidence_calculation -> confidence=0.9349  _answerable=True
    ROUTE route_after_confidence     -> output_answer
[9] output_answer      ->  outcome=ANSWERED

FINAL  outcome=ANSWERED  confidence=0.92–0.93  citations=6  model=openai/gpt-oss-120b
```

**Answer produced (run 2, verbatim):**

> **Skills4Future** is a collaborative program between Shell India Markets Private Limited and the
> Edunet Foundation. It aims to empower youth in higher and vocational education with **green
> skills** through **Artificial Intelligence (AI) technologies**. The initiative focuses on
> experiential, industry-relevant learning to improve employability and prepare students for
> emerging career opportunities…

Grounded, correct, and carrying 6 verified citations.

**Stability — 3 consecutive runs:**

| Run | Outcome | Confidence | Citations | Tokens in/out |
|-----|---------|-----------|:---------:|---------------|
| 1 | ANSWERED | 0.9228 | 6 | 1601 / 166 |
| 2 | ANSWERED | 0.9349 | 6 | 1601 / 133 |
| 3 | ANSWERED | 0.9333 | 6 | 1601 / 141 |

---

## What the pair of traces establishes

The two runs differ in **exactly one** respect: where the query vector came from. That single
substitution turns a total failure into a high-confidence, fully-cited answer, which localises the
remaining fault to stage 2 and nowhere else.

## A hypothesis that was tested and disproved

`_validation_pass` and `_answerable` are written by nodes and read by routes but are **not declared
in `GraphState`**. The upgraded LangGraph (0.3.15) was a plausible suspect for dropping unknown
state keys. Instrumentation settled it:

```
node RETURNED   _validation_pass=True
route RECEIVED  _validation_pass=True
route DECIDED   -> citation_generation
```

The keys survive; LangGraph is not implicated. Recorded because the hypothesis was reasonable and
the disproof is the useful artifact. The undeclared keys remain a latent typing wart (they rely on
`# type: ignore[typeddict-unknown-key]`), but they are not a defect today.
