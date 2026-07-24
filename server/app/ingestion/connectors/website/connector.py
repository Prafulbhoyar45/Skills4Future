"""Website connector for https://skills4future.in/ (Phase 3.1) — the FIRST connector.

Implements the source-specific stages over the generic :class:`Connector` contract. Domain-
scoped, canonical-URL-aware, dedup-friendly, depth-limited, incremental/resumable. All shared
stages (clean/normalize/metadata/validate/save) are inherited — nothing bypasses the pipeline.
"""

from __future__ import annotations

from collections.abc import Iterator

import app.ingestion.connectors.website.discovery as discovery  # leaf import (avoids package cycle)
from app.ingestion.config import IngestionConfig
from app.ingestion.connectors.base import Connector, ExtractResult
from app.ingestion.connectors.website.crawler import Crawler, FetchFn
from app.ingestion.connectors.website.extractor import extract as extract_content
from app.ingestion.models import CrawlState, RawPage


class WebsiteConnector(Connector):
    connector_version = "3.1.0"

    def __init__(
        self, config: IngestionConfig | None = None, *, fetch: FetchFn | None = None
    ) -> None:
        super().__init__(config or IngestionConfig())
        self.connector_id = f"website:{discovery.registrable(self.config.crawl.root_url)}"
        self._crawler = Crawler(self.config.crawl, fetch=fetch)
        self._events: list[tuple[str, str]] = []

    # ---- source-specific stages ----
    def discover(self) -> CrawlState:
        return self._crawler.new_state()

    def crawl(self, state: CrawlState) -> Iterator[RawPage]:
        return self._crawler.crawl(
            state, on_event=lambda kind, url: self._events.append((kind, url))
        )

    def download(self, url: str) -> RawPage | None:
        html = self._crawler._fetch_with_retry(discovery.canonicalize(url))
        if html is None:
            return None
        body, status, last_modified = html
        page_type = discovery.classify(url, None, self.config.crawl)
        return RawPage(
            url=discovery.canonicalize(url),
            canonical_url=discovery.canonicalize(url),
            html=body,
            page_type=page_type,
            depth=0,
            fetched_at="",
            last_modified=last_modified,
            status=status,
        )

    def extract(self, raw: RawPage) -> ExtractResult:
        parsed = extract_content(raw.html)
        # Re-classify with the discovered title (sharper page-type).
        raw.page_type = discovery.classify(raw.url, parsed.title, self.config.crawl)
        canonical = discovery.canonicalize(parsed.canonical or raw.canonical_url)
        return ExtractResult(
            title=(parsed.title or "").strip(),
            language=parsed.lang,
            canonical_url=canonical,
            last_modified=parsed.last_modified,
            blocks=parsed.blocks,
        )

    @property
    def events(self) -> list[tuple[str, str]]:
        return self._events
