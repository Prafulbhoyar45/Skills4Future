# Frontend Validation (Gate 6)

**Date:** 2026-07-25 · Frontend running as a container in the clean deployment.

## Clean startup

```
skills4future-client-1  Up  0.0.0.0:3002->3000/tcp
```
Started via the D-4 configurable port (`CLIENT_PORT=3002`, host 3000 was occupied by an unrelated
container). Configurable-port fix from the prior sprint is now exercised in a live deployment.

## Serving

```
$ curl -s -o /dev/null -w "%{http_code}, %{size_download} bytes" http://localhost:3002/
200, 25784 bytes
```
The Next.js app serves a full 25.8 KB document on the published port.

## Chat + multilingual + citations (through the containerised backend)

Live, real bge-m3 embeddings, no substitution:

| Language | Outcome | Confidence | Citations |
|----------|:-------:|-----------:|:---------:|
| English | answered | 0.884 | 6 |
| Hindi | answered | 0.504 | 6 |
| Gujarati | answered | 0.558 | 6 |

The backend the frontend calls answers in all three languages with citations, on the freshly
bootstrapped KB.

## Routing / health / error handling

| Aspect | Evidence | Class |
|--------|----------|-------|
| Clean startup | container Up, HTTP 200 | **Execution** |
| Serving / routing (SSR shell) | 25.8 KB document returned | **Execution** |
| Chat (backend contract) | 3/3 languages answered with citations | **Execution** |
| Multilingual | en/hi/gu all answered | **Execution** |
| Citations | 6 per answer | **Execution** |
| Health | backend `/api/v1/health/ready` overall=up | **Execution** |
| **Interactive UI routing / error toasts in a browser** | **NOT VERIFIED** — no browser/Playwright run this cycle | NOT VERIFIED |
| **Error handling (transient 503)** | Observed in a prior cycle: `/health/ready` briefly 503 then recovered; UI showed "Something went wrong" when the client had no reachable backend | partial |

## Honest scope note

The frontend **process, port, HTTP serving, and its backend chat contract** are verified by execution.
**In-browser interaction** (clicking through routes, rendering citations in the DOM, error-toast
behaviour) was NOT exercised with a browser or Playwright in this sprint. The 18 committed Playwright
E2E scenarios exist but were not run here.

## Status: PASS for process/serving/backend-contract; browser-interaction NOT VERIFIED.
