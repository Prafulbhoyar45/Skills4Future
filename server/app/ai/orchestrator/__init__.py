"""AI orchestrator facade (AICD §7, LLD §7). Internal port — no public API."""

from app.ai.orchestrator.orchestrator import AIOrchestrator, build_orchestrator

__all__ = ["AIOrchestrator", "build_orchestrator"]
