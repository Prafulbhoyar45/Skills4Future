#!/usr/bin/env python3
"""RC1 release-manifest generator (Phase 2.9).

Reproducible, dependency-free (stdlib) generation of the release package manifests from the
repository's own sources of truth — so the manifest can never drift from what ships:

  release/RC1/VERSION-MANIFEST.json      component versions
  release/RC1/DEPENDENCY-MANIFEST.json   pinned python + node dependencies
  release/RC1/SBOM.spdx.json             minimal SPDX-style Software Bill of Materials
  release/RC1/CHECKSUMS.txt              sha256 of the generated manifests
  release/RC1/ARTIFACT-INVENTORY.json    repository artifact inventory (counts + key files)

Deterministic: no timestamps/random (pass --date to stamp release notes elsewhere). Run:
  python scripts/make_release_manifest.py
"""

from __future__ import annotations

import hashlib
import json
import re
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "release" / "RC1"


def read_pyproject() -> dict:
    data = tomllib.loads((REPO / "server" / "pyproject.toml").read_text(encoding="utf-8"))
    project = data.get("project", {})
    return {
        "name": project.get("name"),
        "version": project.get("version"),
        "python": project.get("requires-python"),
        "dependencies": project.get("dependencies", []),
        "optional": project.get("optional-dependencies", {}),
    }


def read_package_json() -> dict:
    pkg = json.loads((REPO / "client" / "package.json").read_text(encoding="utf-8"))
    return {
        "name": pkg.get("name"),
        "version": pkg.get("version"),
        "node": pkg.get("engines", {}).get("node"),
        "dependencies": pkg.get("dependencies", {}),
        "devDependencies": pkg.get("devDependencies", {}),
    }


def _split_dep(spec: str) -> tuple[str, str]:
    m = re.match(r"^([A-Za-z0-9_.\-\[\]]+)\s*==\s*(.+)$", spec)
    if m:
        return m.group(1), m.group(2)
    return spec, "*"


def build_version_manifest(py: dict, node: dict) -> dict:
    return {
        "release": "RC1",
        "product": "Skills4Future AI Chat Agent",
        "architecture_baseline": "v1.0 (frozen, ARB-approved)",
        "components": {
            "server": {"name": py["name"], "version": py["version"], "python": py["python"]},
            "client": {"name": node["name"], "version": node["version"], "node": node["node"]},
            "api_contract": "v1 (/api/v1)",
            "evaluation_gate": "gate-v1 (thresholds TBC OI-3)",
            "golden_dataset": "golden/v1 (seed; TBC OI-1/OI-8)",
        },
        "phases_completed": [f"2.{i}" for i in range(1, 10)],
    }


def build_dependency_manifest(py: dict, node: dict) -> dict:
    py_runtime = {k: v for k, v in map(_split_dep, py["dependencies"])}
    py_dev = {k: v for k, v in map(_split_dep, py["optional"].get("dev", []))}
    py_optional = {
        group: {k: v for k, v in map(_split_dep, specs)}
        for group, specs in py["optional"].items()
        if group != "dev"
    }
    return {
        "python": {"runtime": py_runtime, "dev": py_dev, "optional": py_optional},
        "node": {"dependencies": node["dependencies"], "devDependencies": node["devDependencies"]},
        "counts": {
            "python_runtime": len(py_runtime),
            "python_dev": len(py_dev),
            "node_deps": len(node["dependencies"]),
            "node_dev": len(node["devDependencies"]),
        },
        "policy": "All production dependencies exact-pinned (SIDA §7). See docs/dependency-policy.md.",
    }


def build_sbom(py: dict, node: dict) -> dict:
    packages = []
    for name, ver in map(_split_dep, py["dependencies"]):
        packages.append({"name": name, "versionInfo": ver, "supplier": "PyPI", "type": "python"})
    for name, ver in node["dependencies"].items():
        packages.append({"name": name, "versionInfo": ver, "supplier": "npm", "type": "npm"})
    return {
        "spdxVersion": "SPDX-2.3",
        "dataLicense": "CC0-1.0",
        "name": "skills4future-chat-agent-RC1",
        "documentNamespace": "urn:s4f:rc1",
        "creationInfo": {"creators": ["Tool: make_release_manifest.py"]},
        "packageCount": len(packages),
        "packages": packages,
    }


def build_artifact_inventory() -> dict:
    def count(pattern: str, root: Path) -> int:
        return sum(1 for p in root.rglob(pattern) if "node_modules" not in p.parts and "__pycache__" not in p.parts)

    return {
        "server_python_files": count("*.py", REPO / "server"),
        "client_ts_files": count("*.ts", REPO / "client") + count("*.tsx", REPO / "client"),
        "docs": count("*.md", REPO / "docs"),
        "phase_exit_reports": count("PHASE-*-EXIT-REPORT.md", REPO / "docs"),
        "ci_workflows": count("*.yml", REPO / ".github" / "workflows"),
        "golden_cases_files": count("cases.jsonl", REPO / "evaluation"),
        "key_entrypoints": {
            "server_asgi": "server/app/main.py",
            "client_root": "client/app/layout.tsx",
            "arch_check": "scripts/arch_check.py",
            "release_gate": "evaluation/harness/release_gate.py",
        },
    }


def write_json(path: Path, obj: dict) -> None:
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    py, node = read_pyproject(), read_package_json()

    files = {
        "VERSION-MANIFEST.json": build_version_manifest(py, node),
        "DEPENDENCY-MANIFEST.json": build_dependency_manifest(py, node),
        "SBOM.spdx.json": build_sbom(py, node),
        "ARTIFACT-INVENTORY.json": build_artifact_inventory(),
    }
    for name, obj in files.items():
        write_json(OUT / name, obj)

    # Checksums of the generated manifests (integrity).
    lines = []
    for name in sorted(files):
        digest = hashlib.sha256((OUT / name).read_bytes()).hexdigest()
        lines.append(f"{digest}  {name}")
    (OUT / "CHECKSUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("RC1 manifests generated in release/RC1/:")
    for name in sorted(files):
        print(f"  - {name}")
    print("  - CHECKSUMS.txt")
    print(f"\nServer {py['name']} v{py['version']} · Client {node['name']} v{node['version']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
