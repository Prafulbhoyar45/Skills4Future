"""Ingestion scheduler (Phase 3.1 foundation).

Runs an ingestion job now (synchronous). A cron/queue-driven scheduler for periodic re-crawls
is a future enhancement — this establishes the seam so the pipeline is schedulable without
changes. No AI, no background infra assumptions.
"""

from __future__ import annotations

from collections.abc import Callable


class Scheduler:
    """Minimal runner. ``run_now`` executes a callable (the pipeline run)."""

    def run_now(self, task: Callable[[], object]) -> object:
        return task()

    def schedule(self, cron: str, task: Callable[[], object]) -> None:  # noqa: ARG002
        raise NotImplementedError("Periodic scheduling is wired in a future phase (cron/queue).")


__all__ = ["Scheduler"]
