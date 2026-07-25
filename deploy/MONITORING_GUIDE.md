# Monitoring Guide — Skills4Future Backend

Lightweight, dependency-free monitoring suitable for a single Always-Free VM.

## Health endpoints (built in)
| Endpoint | Meaning | Use |
|---|---|---|
| `GET /api/v1/health/live` | process is up | Docker HEALTHCHECK, uptime pings |
| `GET /api/v1/health/ready` | dependencies ready (DB reachable) | load-balancer / deploy gate |
| `GET /api/v1/health` | overall | quick curl |
| `GET /api/v1/analytics/health` (admin JWT) | deep: db, vector_store vectors, KB version, embedding provider, **LLM circuit breakers** | ops dashboard |

The `analytics/health` `llm_provider.circuit_breakers` block is the key AI-health signal — it shows each
Groq model's breaker state (`closed`/`open`/`half_open`) and success/failure counts.

## Container-level
```bash
docker ps --format '{{.Names}}\t{{.Status}}'          # includes (healthy)
docker stats --no-stream                              # live CPU/RAM per container
./deploy/health-check.sh                              # one-shot green/red
```
Docker restart policy `unless-stopped` + healthchecks auto-recover crashed containers.

## Logs (bounded)
Production override caps json-file logs (`max-size=10m`, `max-file=3–5`) so logs cannot fill the disk.
```bash
docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml logs -f --tail=200 server
```
Structured JSON logs (python-json-logger) carry a `correlation_id` — grep it to trace one request.
Every HTTP response also returns an `x-request-id` header.

## Uptime / alerting (free options)
- **External uptime:** point a free monitor (UptimeRobot / BetterStack free / Oracle Monitoring) at
  `https://api.<domain>/api/v1/health/live` (1–5 min interval) → email/Slack on failure.
- **On-VM cron alert (no external dep):**
```bash
# /etc/cron.d/s4f-health  — every 5 min; emails/logs on failure
*/5 * * * * ubuntu cd /home/ubuntu/skills4future && ./deploy/health-check.sh >/tmp/s4f-health.log 2>&1 || logger -t s4f "HEALTH FAIL: $(tail -1 /tmp/s4f-health.log)"
```

## What to watch
| Signal | Healthy | Action if not |
|---|---|---|
| `/health/ready` | 200 | check db container + logs |
| container `(healthy)` | all | `docker logs <name>`; recreate |
| RAM (24 GB) | Ollama ~2–4 GB, rest small | if near limit, check for a runaway; restart server |
| Disk (`df -h /`) | < 80% | prune images/logs; check backup retention |
| Groq breakers | mostly `closed` | if all `open` → Groq quota exhausted → paid tier / wait for cooldown |
| Vector count (`chunks`) | stable ≈ 466 | drop → KB issue; re-bootstrap |

## Metrics (optional, already emitted)
The app exposes an internal metrics registry (`app.observability`). If you later add Prometheus, scrape
from the server; not required for the free-tier baseline.
