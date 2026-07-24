"""Ingestion CLI (Phase 3.1).

Commands: crawl · resume · validate · stats · manifest · clean · dry-run.

Run: ``python -m app.ingestion.cli <command> [options]``.
"""

from app.ingestion.cli.main import main

__all__ = ["main"]
