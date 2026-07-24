# Resilience Report (WS3)

**Date:** 2026-07-24 · Phase 5.1 hardening sprint. All figures are execution output. Incomplete workstreams are reported as incomplete.

## Decision: **Option B — documentation aligned to the implemented behaviour**

The audit found the `ProviderRouter` docstring claiming *"manages the fallback chain +
circuit-breaking (LLD §11)"* while no breaker existed. Option A (implement the breaker) is feature
work with real behavioural risk to provider routing; this is explicitly **not a feature sprint**.
Option B was taken: **the documentation now describes exactly what the code does**, and the absence
of a breaker — with its measured operational consequence — is stated plainly rather than hidden.

## What the implementation actually does (now documented)
* static fallback chain: `primary → fallbacks`, first success wins;
* each failure logs `ai.provider.fallback` and advances to the next provider;
* an exhausted chain raises `ProviderUnavailableError`, which the graph converts into an
  **abstention — never a fabricated answer**;
* retry/backoff for transient 429/5xx lives in the provider **adapters**, not the router;
* per-request timeouts are applied by the adapter's HTTP client.

## Consequence stated in the docstring (not hidden)
> Because there is no breaker, a sustained upstream outage makes **every** request traverse the full
> retry + timeout chain before abstaining — measured at **~4.4 s per request** during a provider
> rate-limit incident, versus ~1.0–2.6 s normally.

## Drift protection — 5 automated tests
`tests/ai/test_provider_resilience_contract.py` pins **both sides** so they cannot diverge again:

| Test | Guards |
|------|--------|
| `test_no_circuit_breaker_is_implemented` | asserts no breaker machinery exists in the module |
| `test_docstring_does_not_claim_circuit_breaking` | asserts the false claim cannot reappear and that absence is stated explicitly |
| `test_docstring_describes_the_actual_fallback_behaviour` | asserts the documented behaviour matches reality |
| `test_fallback_chain_uses_next_provider` | implemented fallback works |
| `test_exhausted_chain_raises_for_abstention` | terminal failure raises → abstention, never fabrication |

**Result: 5/5 passing.** This is the first mechanism in the codebase that makes documentation a
*tested artifact* — the root cause of the finding was that prose was never verified.

## Remaining reliability debt (unchanged, now honestly recorded)
A circuit breaker is still worth implementing (P1, 2–3 days). It is deliberately **not** implemented
here so that documentation and implementation match exactly, which was the stated objective.
