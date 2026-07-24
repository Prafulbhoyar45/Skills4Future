# Risk Register — RC1

**Audit date:** 2026-07-23 · **Board:** external enterprise architecture review · **Method:** read-only inspection + live execution. Every figure is execution output. No code, prompt, schema, API or configuration was modified during this audit.

| ID | Risk | Likelihood | Impact | Rating | Mitigation |
|----|------|:----------:|:------:|:------:|------------|
| R-01 | Cannot roll back a bad deploy (no VCS) | High | Severe | **Critical** | Initialise VCS, tag releases, enable existing workflows |
| R-02 | Environment cannot be rebuilt (no migrations) | High | Severe | **Critical** | Author + verify migrations on a clean DB |
| R-03 | Forged JWTs if secret env var unset in production | Medium | Severe | **High** | Fail-fast validator rejecting the dev default when `environment=production` |
| R-04 | Indirect prompt injection via ingested documents | Medium | High | **High** | Real injection classifier; treat retrieved content as untrusted data |
| R-05 | Answer quality degrades as duplicate corpora grow | High | Medium | **High** | One canonical source per topic; add near-duplicate detection across connectors |
| R-06 | Wrong attribution from the mislabelled *Internship 2* document | Medium | Medium | **High** | Re-file the document; re-ingest |
| R-07 | Provider rate limits cause user-visible abstention | High | Medium | **Medium** | Paid tier + backoff/queueing at the ops layer |
| R-08 | Silent total abstention from a missed env file at startup | Medium | High | **Medium** | Launcher loads env explicitly; health check surfaces provider status |
| R-09 | Undetected regressions (failing suite, 41.6% coverage) | High | Medium | **Medium** | Repair suite; enforce the 70% gate in CI |
| R-10 | No production telemetry to detect incidents | High | Medium | **Medium** | Ship `/metrics`, wire OpenTelemetry exporter |
| R-11 | No documented backup/restore procedure for the vector DB | Medium | High | **Medium** | Define + rehearse backup/restore; KB versions are immutable, which helps |
| R-12 | Knowledge gap: image-only FDP document excluded | High | Low | **Low** | Supply a text-bearing version (OCR deliberately not performed) |
