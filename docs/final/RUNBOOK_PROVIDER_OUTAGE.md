# Runbook — Provider Outage

**Date:** 2026-07-24 · For the on-call engineer. Every command here has been executed against the
live system.

## 0. Sixty-second triage

```bash
cd server
python -m scripts.preflight_check            # exit 0 = clear · 1 = user impact · 2 = warnings
python -m scripts.preflight_check --no-quota  # same, without spending quota
```

Sample output during the real outage:
```
gemini_embedding_quota                 FAIL   quota exhausted
readiness_truthful                     PASS   overall=down; down=['embedding_provider']
11 checks · 1 FAIL · 0 WARN            exit 1
```

Then read readiness — it names the failing component:
```bash
curl -s localhost:8000/health/ready | jq '.status, .components[]'
```

## 1. Decide from the failing component

| Component DOWN | Meaning | Go to |
|----------------|---------|-------|
| `embedding_provider` | No query can be embedded → every question abstains | §2 |
| `generation_provider` | Retrieval works, no answer can be written | §3 |
| `knowledge_base` | No active KB version, or missing embeddings | §4 |
| `vector_search` | pgvector or the index is unavailable | §4 |
| `database` / `configuration` | Infrastructure or config | standard infra runbook |

Read the `detail` string — it carries the failure kind and the provider's own message.

## 2. Embedding provider DOWN

### 2a. `quota_exhausted` (the 2026-07-24 case)

```
embedding_provider  down  quota exhausted (429 You exceeded your current quota ...)
```

**Impact:** 100% of questions abstain. No wrong answers — grounded-or-abstain holds.

**Do NOT** switch the embedding provider or model. All 131 stored vectors are
`gemini:gemini-embedding-001@1536`; a different model puts queries in a different space and returns
plausible-but-wrong chunks that nothing downstream can detect. Boot validation will refuse to start
anyway.

| Option | When | Effect |
|--------|------|--------|
| **Wait for the daily window** | Default | Self-heals; readiness flips back automatically |
| Raise the quota / paid tier | Impact unacceptable | Immediate |
| Re-embed the corpus into a new KB version with a new provider | Only if Gemini is permanently unavailable | Large; requires a new immutable KB version, never an in-place swap |

Confirm recovery:
```bash
python -m scripts.preflight_check    # expect exit 0
curl -s localhost:8000/health/ready | jq .status   # expect "up"
```

**Then find who spent it.** Both historical exhaustions came from benchmark runs on production
credentials, not user traffic. Check for recent bulk jobs and confirm they used the `benchmark`
profile (`CREDENTIAL_ISOLATION_GUIDE.md`).

### 2b. `unauthorized` / `not_configured`

Credential invalid, revoked or missing. Rotate it into `server/.env` (git-ignored) or the vault and
restart. Never print or commit the key.

### 2c. Capability probe failing

```
embedding_provider  down  configured embedding model 'X' not offered by provider
```
The model was renamed or withdrawn. **Do not simply pick another model** — it must match the stored
vectors, or startup will (correctly) refuse.

## 3. Generation provider DOWN

### 3a. `quota_exhausted` — per-model daily tokens

```
Rate limit reached for model `llama-3.3-70b-versatile` ... tokens per day (TPD):
Limit 100000, Used 99980, Requested 1483
```

Groq meters **per model**, so the fix is configuration only:

```bash
# verify a sibling model has budget
python - <<'EOF'
import httpx, os
k, base = os.environ["GROK_API_KEY"], os.environ["GROK_BASE_URL"]
for m in ("openai/gpt-oss-120b", "openai/gpt-oss-20b", "llama-3.1-8b-instant"):
    r = httpx.post(f"{base}/chat/completions",
                   headers={"Authorization": f"Bearer {k}"},
                   json={"model": m, "messages":[{"role":"user","content":"hi"}], "max_tokens":4},
                   timeout=30)
    print(m, r.status_code, r.headers.get("x-ratelimit-remaining-tokens"))
EOF
# then switch
#   S4F_AI_CHAT_MODEL=openai/gpt-oss-120b   (server/.env) and restart
```

⚠️ **A small probe does not prove capacity.** With 20 tokens left the exhausted model still returned
200 for a 42-token request while failing every real 1,500-token prompt. Trust readiness and real
traffic, not a toy call.

### 3b. Chain exhausted → `PROVIDER_UNAVAILABLE`

The fallback chain is `[grok, ollama]` and **ollama is not installed**, so there is effectively no
fallback: ~3.8 s of retries, then abstain. Known limitation (backlog **M-06**).

## 4. Knowledge base / vector search DOWN

| Detail | Cause | Action |
|--------|-------|--------|
| `no active KB version` | No version flagged `is_active` | Activate the intended version |
| `active version … has 0 chunks` | Published empty | Roll back to the previous version |
| `N/M chunks embedded` | Embedding run incomplete | Finish it; do not serve a partial version |
| `pgvector extension missing` | Extension absent | `CREATE EXTENSION vector` |
| `similarity search returned 0` | Table empty or index broken | Investigate before serving |

## 5. Service refuses to START

Boot validation aborts only on faults that cannot self-heal:

```
boot.validation.fatal  <reason>
```

| Message contains | Fix |
|------------------|-----|
| `not a known provider` | Correct `S4F_AI_EMBEDDING_PROVIDER` / `S4F_AI_LLM_PROVIDER` |
| `no real adapter` | Only `gemini` embeds; only `gemini`/`grok` generate |
| `no API credential` | Supply the key for the selected provider |
| `ALLOW_MOCK_EMBEDDINGS is enabled in production` | Set it to `false` — mock vectors corrupt retrieval and ingestion |
| `stored vectors are incompatible` | Restore the matching model, or build a new KB version. **Never force it** |
| `non-production credentials` | Set `S4F_AI_CREDENTIAL_PROFILE=production` |

Quota exhaustion is deliberately **not** fatal — the service starts and reports NOT READY so it can
recover in place instead of crash-looping.

## 6. Reading the per-query record

Every query emits one `ai.query.completed` line:

```json
{"outcome":"abstained","abstention_reason":"no_context","provider_failure_count":3,
 "provider_failures":[{"role":"embedding","provider":"gemini","kind":"quota_exhausted"}],
 "retrieval_ms":2947.4,"generation_ms":null,"retrieved_chunks":null}
```

| Pattern | Diagnosis |
|---------|-----------|
| `provider_failures[].kind=quota_exhausted`, `retrieved_chunks=null` | Embedding provider down (§2) |
| `retrieved_chunks>0`, `generation_ms=null`, `abstention_reason=provider_unavailable` | Generation down (§3) |
| `retrieved_chunks=0`, no provider failures | Genuine knowledge gap — correct abstention |
| `outcome=answered`, `citations=0` | Should be impossible; citation-required invariant breached — escalate |

## 7. Escalation

| Severity | Condition |
|----------|-----------|
| **PAGE** | `embedding_provider` DOWN, or readiness DOWN >5 min |
| **HIGH** | `generation_provider` DOWN; KB DOWN |
| **MEDIUM** | Any component DEGRADED; `ai.provider.quota_low` |
| **LOW** | Isolated 429s absorbed by retries |

## 8. Post-incident checklist

- [ ] Which workload consumed the quota — serving, or an evaluation job?
- [ ] If evaluation: was it on the `benchmark` profile? If not, why did the guard not stop it?
- [ ] Did readiness reflect the outage within one poll?
- [ ] Did `preflight_check` fail before users noticed?
- [ ] Is a new failure mode missing from this runbook?
