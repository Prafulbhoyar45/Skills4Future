#!/usr/bin/env python3
"""Final validation runner (Phase 2.9 §9/§13).

Executes every gate that can run OFFLINE and writes a machine-readable validation report to
release/RC1/FINAL-VALIDATION-REPORT.json. Gates that require network/DB/browser (docker build,
npm ci, next build, pytest -m db, staging perf) are recorded as DEFERRED-TO-CI with the exact
command, not silently passed. Exit code is non-zero if any offline gate fails.
"""

from __future__ import annotations

import compileall
import importlib
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))  # make `evaluation` importable when run as a script
results: list[dict] = []


def record(name: str, status: str, detail: str = "") -> None:
    results.append({"gate": name, "status": status, "detail": detail})
    mark = {"PASS": "PASS", "FAIL": "FAIL", "DEFERRED": "DEFER"}.get(status, "?")
    print(f"  [{mark}] {name}: {status} {detail}".rstrip())


def gate_arch_check() -> None:
    r = subprocess.run([sys.executable, str(REPO / "scripts" / "arch_check.py")], capture_output=True, text=True)
    record("architecture_fitness", "PASS" if r.returncode == 0 else "FAIL", (r.stdout + r.stderr).strip().splitlines()[-1] if (r.stdout or r.stderr) else "")


def gate_compile() -> None:
    ok = compileall.compile_dir(str(REPO / "server"), quiet=1, force=True)
    ok = compileall.compile_dir(str(REPO / "evaluation"), quiet=1, force=True) and ok
    record("python_compile", "PASS" if ok else "FAIL")


def gate_scorers() -> None:
    try:
        mod = importlib.import_module("evaluation.tests.test_scorers")
        tests = [n for n in dir(mod) if n.startswith("test_")]
        for n in tests:
            getattr(mod, n)()
        record("scorer_tests", "PASS", f"{len(tests)}/{len(tests)} passed")
    except Exception as exc:  # noqa: BLE001
        record("scorer_tests", "FAIL", str(exc))


def gate_eval_machinery() -> None:
    r = subprocess.run(
        [sys.executable, "-m", "evaluation.harness.release_gate",
         "--dataset", "evaluation/datasets/golden/v1/cases.jsonl"],
        capture_output=True, text=True, cwd=str(REPO),
    )
    try:
        report = json.loads(r.stdout)
        blocks = not report["gates"][0]["passed"]  # dry stub must fail grounding → gate blocks
        record("eval_gate_machinery", "PASS" if (r.returncode == 0 and blocks) else "FAIL",
               f"{report['metrics']['total']} cases; gate blocks non-performing = {blocks}")
    except Exception as exc:  # noqa: BLE001
        record("eval_gate_machinery", "FAIL", str(exc))


def gate_todo_blockers() -> None:
    import re

    pat = re.compile(r"\b(TODO|FIXME)\b")
    exclude = re.compile(r"placeholder|later phase|TBC|# noqa")
    hits = 0
    for base in ("server/app", "client/app", "client/features", "client/components"):
        for p in (REPO / base).rglob("*"):
            if p.suffix in {".py", ".ts", ".tsx"} and "node_modules" not in p.parts:
                for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                    if pat.search(line) and not exclude.search(line):
                        hits += 1
    record("no_blocker_todos", "PASS" if hits == 0 else "FAIL", f"{hits} blocker markers")


def gate_frontend_no_ai() -> None:
    import re

    pat = re.compile(r"\b(langgraph|langchain|pgvector|GroundingGate|buildPrompt)\b")
    leaks = [
        str(p.relative_to(REPO))
        for base in ("client/app", "client/features", "client/components", "client/hooks", "client/services")
        for p in (REPO / base).rglob("*.ts*")
        if "node_modules" not in p.parts and pat.search(p.read_text(encoding="utf-8", errors="ignore"))
    ]
    record("frontend_zero_ai", "PASS" if not leaks else "FAIL", ", ".join(leaks))


def gate_secret_hygiene() -> None:
    committed = [
        str(p.relative_to(REPO))
        for p in REPO.rglob(".env")
        if "node_modules" not in p.parts and "example" not in p.name
    ]
    record("secret_hygiene", "PASS" if not committed else "FAIL", ", ".join(committed))


def deferred_ci_gates() -> None:
    for name, cmd in [
        ("server_lint_type_test", "cd server && ruff check . && mypy app && pytest (Postgres service)"),
        ("client_build", "cd client && npm ci && npm run check && npm run build"),
        ("docker_build", "docker build server && docker build client"),
        ("openapi_validation", "generate + validate OpenAPI 3.1 from FastAPI app"),
        ("dependency_audit", "pip-audit + npm audit (security.yml)"),
        ("db_integration_and_eval_live", "S4F_RUN_DB_TESTS=true pytest + live release-gate"),
        ("staging_performance", "loadtest.py + Lighthouse against a running instance"),
    ]:
        record(name, "DEFERRED", cmd)


def main() -> int:
    print("Final validation (offline gates):")
    for fn in (gate_arch_check, gate_compile, gate_scorers, gate_eval_machinery,
               gate_todo_blockers, gate_frontend_no_ai, gate_secret_hygiene):
        fn()
    print("\nDeferred to CI / staging (require network/DB/browser):")
    deferred_ci_gates()

    offline = [r for r in results if r["status"] != "DEFERRED"]
    passed = sum(1 for r in offline if r["status"] == "PASS")
    report = {
        "release": "RC1",
        "offline_gates": {"passed": passed, "total": len(offline)},
        "all_offline_passed": passed == len(offline),
        "results": results,
    }
    out = REPO / "release" / "RC1" / "FINAL-VALIDATION-REPORT.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"\nOffline gates: {passed}/{len(offline)} passed → {out.relative_to(REPO)}")
    return 0 if report["all_offline_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
