#!/usr/bin/env python3
"""Architecture fitness test (Phase 2.8 Integration Verification).

Static, dependency-free (stdlib AST only) verification that the IMPLEMENTATION obeys the
frozen architecture invariants. Runs offline and in CI (release gate). Exits non-zero on any
violation. This is the "arch-check" promised since Phase 2.1 (LLD §8).

Checks:
  1. No circular imports within the `app` package.
  2. Thin API: routers do not import AI/retrieval/prompt/vector internals directly.
  3. Layering: `app.ai` never imports `app.api`/`app.business`; `app.knowledge` never imports `app.api`.
  4. Import resolution: every `from app... import X` resolves to a real definition/module.
  5. Grounded-or-abstain invariant present: grounding gate + hallucination guard + abstention exist.
  6. Frontend contains zero AI logic (grep the client for AI/vector/prompt terms).

Usage: python scripts/arch_check.py [--repo <root>]
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SERVER = REPO / "server"
CLIENT = REPO / "client"
APP = SERVER / "app"

violations: list[str] = []


def fail(msg: str) -> None:
    violations.append(msg)


# ---------------------------------------------------------------------------
def module_name(path: Path) -> str:
    rel = path.relative_to(SERVER).with_suffix("")
    parts = list(rel.parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def iter_py(root: Path):
    for p in root.rglob("*.py"):
        if "__pycache__" not in p.parts:
            yield p


def parse_imports(path: Path) -> list[tuple[str, list[str]]]:
    """Return [(module, [names])] for `app.*` imports."""
    out: list[tuple[str, list[str]]] = []
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError as exc:
        fail(f"[syntax] {path}: {exc}")
        return out
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("app."):
            out.append((node.module, [a.name for a in node.names]))
        elif isinstance(node, ast.Import):
            for a in node.names:
                if a.name.startswith("app."):
                    out.append((a.name, []))
    return out


# ---------------------------------------------------------------------------
def parse_runtime_toplevel_imports(path: Path) -> list[str]:
    """Top-level `app.*` imports that EXECUTE at import time.

    Excludes imports under ``if TYPE_CHECKING:`` (never executed) and imports inside function
    bodies (deferred/lazy — cannot cause an import-time cycle). This is the correct model for
    runtime circular-import detection.
    """
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError:
        return []
    targets: list[str] = []
    for node in tree.body:  # top level only
        if isinstance(node, ast.If):
            # Skip `if TYPE_CHECKING:` blocks entirely.
            test = node.test
            is_typecheck = (isinstance(test, ast.Name) and test.id == "TYPE_CHECKING") or (
                isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING"
            )
            if is_typecheck:
                continue
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("app."):
            targets.append(node.module)
        elif isinstance(node, ast.Import):
            targets.extend(a.name for a in node.names if a.name.startswith("app."))
    return targets


def check_no_cycles() -> None:
    graph: dict[str, set[str]] = {}
    modules = {module_name(p) for p in iter_py(APP)}
    for path in iter_py(APP):
        mod = module_name(path)
        deps: set[str] = set()
        for target in parse_runtime_toplevel_imports(path):
            # normalize to a known module (longest prefix that is a real module)
            cand = target
            while cand and cand not in modules:
                cand = cand.rsplit(".", 1)[0] if "." in cand else ""
            if cand and cand != mod:
                deps.add(cand)
        graph[mod] = deps

    # DFS cycle detection
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {m: WHITE for m in graph}
    stack: list[str] = []

    def dfs(u: str) -> None:
        color[u] = GRAY
        stack.append(u)
        for v in graph.get(u, ()):  # only intra-app edges
            if color.get(v, BLACK) == GRAY:
                i = stack.index(v)
                fail(f"[cycle] circular import: {' -> '.join(stack[i:] + [v])}")
            elif color.get(v, BLACK) == WHITE:
                dfs(v)
        stack.pop()
        color[u] = BLACK

    for m in list(graph):
        if color[m] == WHITE:
            dfs(m)


def check_thin_api() -> None:
    forbidden = ("app.ai.graph", "app.ai.retrieval", "app.ai.embeddings", "app.ai.reranking",
                 "app.ai.prompting", "app.ai.guardrails", "app.ai.citations", "app.ai.confidence")
    routers = APP / "api" / "v1" / "routers"
    for path in iter_py(routers):
        for target, _ in parse_imports(path):
            if target.startswith(forbidden):
                fail(f"[thin-api] router {path.name} imports AI internal '{target}' (must delegate to orchestrator)")


def check_layering() -> None:
    rules = [
        (APP / "ai", ("app.api", "app.business"), "AI layer must not import API/business"),
        (APP / "knowledge", ("app.api",), "Knowledge layer must not import API"),
        (APP / "domain", ("app.api", "app.business", "app.infrastructure", "app.ai"), "Domain must depend only on stdlib/ports"),
    ]
    for root, forbidden, why in rules:
        if not root.exists():
            continue
        for path in iter_py(root):
            for target, _ in parse_imports(path):
                if target.startswith(forbidden):
                    fail(f"[layering] {path.relative_to(SERVER)} imports '{target}': {why}")


def check_import_resolution() -> None:
    """Every `from app... import Name` must resolve to a def/class/assignment or submodule."""
    modules = {module_name(p): p for p in iter_py(APP)}
    # Build exported-names index per module (top-level defs/classes/assignments + __all__).
    defined: dict[str, set[str]] = {}
    for mod, path in modules.items():
        names: set[str] = set()
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.add(node.name)
            elif isinstance(node, ast.Assign):
                for t in node.targets:
                    if isinstance(t, ast.Name):
                        names.add(t.id)
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                names.add(node.target.id)
            elif isinstance(node, ast.ImportFrom):
                names.update(a.asname or a.name for a in node.names)
            elif isinstance(node, ast.Import):
                names.update((a.asname or a.name.split(".")[0]) for a in node.names)
        defined[mod] = names

    submodules: dict[str, set[str]] = {}
    for mod in modules:
        if "." in mod:
            parent, child = mod.rsplit(".", 1)
            submodules.setdefault(parent, set()).add(child)

    for path in iter_py(APP):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module and node.module in modules:
                target = node.module
                exported = defined.get(target, set()) | submodules.get(target, set())
                for alias in node.names:
                    if alias.name == "*":
                        continue
                    if alias.name not in exported:
                        fail(f"[unresolved] {path.relative_to(SERVER)}: 'from {target} import {alias.name}' not found")


def check_grounding_invariant() -> None:
    required = {
        APP / "ai" / "guardrails" / "grounding.py": ("GroundingGate",),
        APP / "ai" / "guardrails" / "hallucination.py": ("HallucinationGuard",),
    }
    for path, symbols in required.items():
        if not path.exists():
            fail(f"[invariant] missing guardrail file {path.name}")
            continue
        text = path.read_text(encoding="utf-8")
        for sym in symbols:
            if sym not in text:
                fail(f"[invariant] {path.name} missing '{sym}' (grounded-or-abstain)")
    # Abstention must be reachable from the AI contracts.
    contracts = (APP / "ai" / "contracts.py").read_text(encoding="utf-8")
    if "ABSTAINED" not in contracts or "AbstentionReason" not in contracts:
        fail("[invariant] AnswerOutcome.ABSTAINED / AbstentionReason missing from ai.contracts")


def check_frontend_no_ai() -> None:
    if not CLIENT.exists():
        return
    pattern = re.compile(r"\b(langgraph|langchain|pgvector|cosine_distance|buildPrompt|GroundingGate)\b")
    for path in CLIENT.rglob("*.ts*"):
        if "node_modules" in path.parts:
            continue
        if pattern.search(path.read_text(encoding="utf-8")):
            fail(f"[frontend] AI logic reference in {path.relative_to(CLIENT)}")


def main() -> int:
    check_no_cycles()
    check_thin_api()
    check_layering()
    check_import_resolution()
    check_grounding_invariant()
    check_frontend_no_ai()

    if violations:
        print(f"arch-check FAILED with {len(violations)} violation(s):", file=sys.stderr)
        for v in violations:
            print(f"  - {v}", file=sys.stderr)
        return 1
    print("arch-check PASSED: architecture invariants hold.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
