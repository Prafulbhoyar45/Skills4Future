"""Ingestion CLI implementation (Phase 3.1).

Thin command surface over the pipeline. NO AI, NO embeddings — only knowledge preparation.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from dataclasses import replace
from pathlib import Path

from app.ingestion.config import DEFAULT_CONFIG, IngestionConfig
from app.ingestion.connectors.pdf import PdfConnector
from app.ingestion.connectors.website import WebsiteConnector
from app.ingestion.pipeline import IngestionPipeline

# Known knowledge sources. Adding a source = one entry here + a Connector; the pipeline,
# registration, chunking, embedding and publication stages are unchanged and shared.
SOURCES = ("website", "pdf")
DEFAULT_PDF_ROOT = "knowledge_sources"


def _selected_sources(args) -> list[str]:  # type: ignore[no-untyped-def]
    """Resolve --source into a concrete list. Defaults to 'website' (previous behaviour)."""
    source = getattr(args, "source", None) or "website"
    return list(SOURCES) if source == "all" else [source]


def _pdf_root(args) -> str:  # type: ignore[no-untyped-def]
    return getattr(args, "input", None) or DEFAULT_PDF_ROOT


def _connector(config: IngestionConfig, source: str, args):  # type: ignore[no-untyped-def]
    if source == "pdf":
        return PdfConnector(config, root=_pdf_root(args))
    return WebsiteConnector(config)


def _connector_id(config: IngestionConfig, source: str, args) -> str:  # type: ignore[no-untyped-def]
    if source == "pdf":
        return f"pdf:{Path(_pdf_root(args)).name}"
    return f"website:{config.crawl.allowed_domains[0]}"


def _config(args) -> IngestionConfig:  # type: ignore[no-untyped-def]
    crawl = DEFAULT_CONFIG.crawl
    if getattr(args, "root", None):
        crawl = replace(crawl, root_url=args.root)
    if getattr(args, "max_depth", None) is not None:
        crawl = replace(crawl, max_depth=args.max_depth)
    if getattr(args, "max_pages", None) is not None:
        crawl = replace(crawl, max_pages=args.max_pages)
    storage = DEFAULT_CONFIG.storage
    if getattr(args, "output", None):
        storage = replace(storage, output_dir=args.output)
    return IngestionConfig(crawl=crawl, validation=DEFAULT_CONFIG.validation, storage=storage)


def _pipeline(config: IngestionConfig, connector=None) -> IngestionPipeline:  # type: ignore[no-untyped-def]
    return IngestionPipeline(connector or WebsiteConnector(config), config)


def _print_summary(report) -> None:  # type: ignore[no-untyped-def]
    m = report.job.metrics
    print(
        json.dumps(
            {
                "job_id": report.job.job_id,
                "documents": len(report.documents),
                "fetched": m.pages_fetched,
                "skipped": m.pages_skipped,
                "duplicates": m.duplicates,
                "invalid": m.invalid,
                "errors": len(report.errors),
                "warnings": len(report.warnings),
                "by_page_type": m.by_page_type,
                "by_category": m.by_category,
                "manifests": [Path(p).name for p in report.manifests_written],
            },
            indent=2,
        )
    )


def cmd_crawl(args, *, dry_run: bool = False, resume: bool = False) -> int:  # type: ignore[no-untyped-def]
    config = _config(args)
    for source in _selected_sources(args):
        connector = _connector(config, source, args)
        print(f"== source: {source} ({connector.connector_id}) ==")
        report = _pipeline(config, connector).run(dry_run=dry_run, resume=resume)
        _print_summary(report)
        # PDF connector additionally reports skipped/defective documents (never repaired).
        issues = getattr(connector, "issues", None)
        if issues is not None:
            print(
                json.dumps(
                    {
                        "skipped": [i.to_dict() for i in issues],
                        "validated_documents": [
                            d.to_dict() for d in getattr(connector, "documents", [])
                        ],
                    },
                    indent=2,
                )
            )
    return 0


def cmd_validate(args) -> int:  # type: ignore[no-untyped-def]
    config = _config(args)
    connector_id = _connector_id(config, _selected_sources(args)[0], args)
    base = Path(config.storage.output_dir) / connector_id.replace(":", "_").replace("/", "_")
    manifest = base / "manifests" / "document_manifest.json"
    if not manifest.exists():
        print(f"No document_manifest.json under {base}. Run 'crawl' first.", file=sys.stderr)
        return 1
    docs = json.loads(manifest.read_text(encoding="utf-8")).get("documents", [])
    problems = 0
    for d in docs:
        md_path = base / d["path"] / "content.md"
        if not md_path.exists():
            print(f"  MISSING content.md for {d['document_id']}")
            problems += 1
            continue
        text = md_path.read_text(encoding="utf-8")
        if len(text.strip()) < config.validation.min_content_chars:
            print(f"  SHORT {d['document_id']}")
            problems += 1
        if text.count("```") % 2 != 0:
            print(f"  MALFORMED code fences {d['document_id']}")
            problems += 1
    print(f"Validated {len(docs)} documents · {problems} problem(s).")
    return 0 if problems == 0 else 1


def _load_manifest(config: IngestionConfig, name: str, connector_id: str | None = None):  # type: ignore[no-untyped-def]
    connector_id = connector_id or f"website:{config.crawl.allowed_domains[0]}"
    base = Path(config.storage.output_dir) / connector_id.replace(":", "_").replace("/", "_")
    path = base / "manifests" / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def cmd_stats(args) -> int:  # type: ignore[no-untyped-def]
    config = _config(args)
    stats = _load_manifest(
        config, "statistics.json", _connector_id(config, _selected_sources(args)[0], args)
    )
    if stats is None:
        print("No statistics.json. Run 'crawl' first.", file=sys.stderr)
        return 1
    print(json.dumps(stats, indent=2))
    return 0


def cmd_manifest(args) -> int:  # type: ignore[no-untyped-def]
    config = _config(args)
    connector_id = _connector_id(config, _selected_sources(args)[0], args)
    for name in (
        "crawl_manifest.json",
        "document_manifest.json",
        "statistics.json",
        "errors.json",
        "warnings.json",
    ):
        obj = _load_manifest(config, name, connector_id)
        print(f"== {name} ==")
        print(json.dumps(obj, indent=2) if obj is not None else "  (missing)")
    return 0


def cmd_clean(args) -> int:  # type: ignore[no-untyped-def]
    out = Path(_config(args).storage.output_dir)
    if not out.exists():
        print("Nothing to clean.")
        return 0
    if not args.yes:
        print(f"Refusing to delete {out} without --yes.", file=sys.stderr)
        return 1
    shutil.rmtree(out)
    print(f"Removed {out}.")
    return 0


# --- Phase 3.2 loader commands (additive; Phase 3.1 handlers above are untouched) ---
def _run_loader(args, method: str) -> int:  # type: ignore[no-untyped-def]
    import asyncio
    import json as _json

    from app.ingestion.loader.orchestrator import KnowledgeLoader

    config = _config(args)
    for source in _selected_sources(args):
        connector_id = _connector_id(config, source, args)
        loader = KnowledgeLoader(config.storage.output_dir, connector_id)
        report = asyncio.run(getattr(loader, method)())
        print(
            _json.dumps(
                {
                    "source": source,
                    "connector_id": connector_id,
                    "stage": report.stage,
                    "kb_version_id": report.kb_version_id,
                    "metrics": report.metrics.to_dict(),
                    "details": report.details,
                },
                indent=2,
            )
        )
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="app.ingestion.cli", description="Skills4Future knowledge ingestion (no embeddings)"
    )
    sub = p.add_subparsers(dest="command", required=True)

    def common(sp):  # type: ignore[no-untyped-def]
        sp.add_argument(
            "--source",
            choices=[*SOURCES, "all"],
            default="website",
            help="Knowledge source to ingest (default: website)",
        )
        sp.add_argument("--input", help=f"PDF repository root (default: {DEFAULT_PDF_ROOT})")
        sp.add_argument("--root", help="Root URL (default: skills4future.in)")
        sp.add_argument("--max-depth", type=int)
        sp.add_argument("--max-pages", type=int)
        sp.add_argument("--output", help="Output store directory")

    for name in ("crawl", "resume", "dry-run", "validate", "stats", "manifest"):
        sp = sub.add_parser(name)
        common(sp)
    # Phase 3.2 loader commands (consume Phase 3.1 output → existing platform services).
    for name in ("register", "approve", "embed", "index", "publish", "verify"):
        sp = sub.add_parser(name)
        common(sp)
    sp_clean = sub.add_parser("clean")
    common(sp_clean)
    sp_clean.add_argument("--yes", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    dispatch = {
        "crawl": lambda: cmd_crawl(args),
        "resume": lambda: cmd_crawl(args, resume=True),
        "dry-run": lambda: cmd_crawl(args, dry_run=True),
        "validate": lambda: cmd_validate(args),
        "stats": lambda: cmd_stats(args),
        "manifest": lambda: cmd_manifest(args),
        "clean": lambda: cmd_clean(args),
        # Phase 3.2 loader
        "register": lambda: _run_loader(args, "register"),
        "approve": lambda: _run_loader(args, "approve"),
        "embed": lambda: _run_loader(args, "embed"),
        "index": lambda: _run_loader(args, "verify"),
        "publish": lambda: _run_loader(args, "publish"),
        "verify": lambda: _run_loader(args, "verify"),
    }
    return dispatch[args.command]()


if __name__ == "__main__":
    raise SystemExit(main())
