"""DOCX connector PLACEHOLDER (Phase 3.1 — future). See pdf/ for the pattern."""

from __future__ import annotations

from collections.abc import Iterator

from app.ingestion.connectors.base import Connector, ExtractResult
from app.ingestion.models import CrawlState, RawPage


class DocxConnector(Connector):
    connector_id = "docx"

    def discover(self) -> CrawlState:
        raise NotImplementedError("DOCX connector is a future phase")

    def crawl(self, state: CrawlState) -> Iterator[RawPage]:
        raise NotImplementedError("DOCX connector is a future phase")

    def download(self, url: str) -> RawPage | None:
        raise NotImplementedError("DOCX connector is a future phase")

    def extract(self, raw: RawPage) -> ExtractResult:
        raise NotImplementedError("DOCX connector is a future phase")


__all__ = ["DocxConnector"]
