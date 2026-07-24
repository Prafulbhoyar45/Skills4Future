"""Lightweight load / latency harness (Phase 2.8 performance verification).

Dependency-free (stdlib). Fires N concurrent requests at an endpoint and reports latency
percentiles + error rate. Run against a RUNNING instance in staging (SIDA §11 peak testing) —
NOT in offline CI. Defaults target the public liveness probe (no auth needed).

Usage:
  python -m evaluation.perf.loadtest --url http://localhost:8000/health/live --n 500 --concurrency 50
"""

from __future__ import annotations

import argparse
import statistics
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor


def _one(url: str) -> tuple[bool, float]:
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            ok = 200 <= resp.status < 400
    except Exception:
        ok = False
    return ok, (time.perf_counter() - start) * 1000.0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="http://localhost:8000/health/live")
    p.add_argument("--n", type=int, default=200)
    p.add_argument("--concurrency", type=int, default=20)
    args = p.parse_args(argv)

    latencies: list[float] = []
    errors = 0
    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        for ok, ms in pool.map(lambda _: _one(args.url), range(args.n)):
            latencies.append(ms)
            errors += 0 if ok else 1

    latencies.sort()
    pct = lambda q: latencies[min(len(latencies) - 1, int(q * len(latencies)))]
    print(f"requests={args.n} concurrency={args.concurrency} errors={errors} "
          f"p50={pct(0.5):.1f}ms p95={pct(0.95):.1f}ms p99={pct(0.99):.1f}ms "
          f"mean={statistics.mean(latencies):.1f}ms")
    return 1 if errors > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
