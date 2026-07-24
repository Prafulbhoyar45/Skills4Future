"""PPT connector PLACEHOLDER (Phase 3.1 — future). See pdf/ for the pattern."""

from __future__ import annotations

from collections.abc import Iterator

from app.ingestion.connectors.base import Connector, ExtractResult
from app.ingestion.models import CrawlState, RawPage


class PptConnector(Connector):
    connector_id = "ppt"

    def discover(self) -> CrawlState:
        raise NotImplementedError("PPT connector is a future phase")

    def crawl(self, state: CrawlState) -> Iterator[RawPage]:
        raise NotImplementedError("PPT connector is a future phase")

    def download(self, url: str) -> RawPage | None:
        raise NotImplementedError("PPT connector is a future phase")

    def extract(self, raw: RawPage) -> ExtractResult:
        raise NotImplementedError("PPT connector is a future phase")


__all__ = ["PptConnector"]
