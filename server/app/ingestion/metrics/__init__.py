"""Ingestion metrics (Phase 3.1). Plain counters for observability."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class IngestionMetrics:
    pages_fetched: int = 0
    pages_skipped: int = 0
    extracted: int = 0
    normalized: int = 0
    validated: int = 0
    invalid: int = 0
    duplicates: int = 0
    saved: int = 0
    errors: int = 0
    warnings: int = 0
    retries: int = 0
    by_page_type: dict[str, int] = field(default_factory=dict)
    by_category: dict[str, int] = field(default_factory=dict)

    def bump(self, name: str, value: int = 1) -> None:
        setattr(self, name, getattr(self, name) + value)

    def count_type(self, page_type: str) -> None:
        self.by_page_type[page_type] = self.by_page_type.get(page_type, 0) + 1

    def count_category(self, category: str) -> None:
        self.by_category[category] = self.by_category.get(category, 0) + 1

    def to_dict(self) -> dict:
        return self.__dict__.copy()


__all__ = ["IngestionMetrics"]
