"""Website crawler (Phase 3.1). BFS over the allowed domain with depth + page caps.

Network I/O uses stdlib ``urllib``; a pluggable ``fetch`` callable lets tests/dry-run supply
fixture HTML with NO network. Maintains resumable :class:`CrawlState`, honors ignore rules,
canonical URLs, dedup, robots ``noindex``, and retries.
"""

from __future__ import annotations

import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from datetime import UTC, datetime

import app.ingestion.connectors.website.discovery as discovery  # leaf import (avoids package cycle)
from app.ingestion.config import CrawlConfig
from app.ingestion.models import CrawlState, PageType, RawPage

# fetch(url) -> (html, status, last_modified) | raises on failure
FetchFn = Callable[[str], tuple[str, int, "str | None"]]


def http_fetch(config: CrawlConfig) -> FetchFn:
    def _fetch(url: str) -> tuple[str, int, str | None]:
        req = urllib.request.Request(  # noqa: S310 - http(s) crawl is this connector's purpose;
            # URLs are canonicalised and domain-restricted by discovery before reaching here.
            url,
            headers={"User-Agent": config.user_agent},
        )
        with urllib.request.urlopen(req, timeout=config.request_timeout_seconds) as resp:  # noqa: S310
            charset = resp.headers.get_content_charset() or "utf-8"
            html = resp.read().decode(charset, "replace")
            return html, resp.status, resp.headers.get("Last-Modified")

    return _fetch


class Crawler:
    def __init__(self, config: CrawlConfig, *, fetch: FetchFn | None = None) -> None:
        self._config = config
        self._fetch = fetch or http_fetch(config)

    def _now(self) -> str:
        return datetime.now(UTC).isoformat()

    def new_state(self) -> CrawlState:
        root = discovery.canonicalize(self._config.root_url)
        state = CrawlState(root_url=root, domain=discovery.registrable(root))
        state.queued.append((root, 0))
        state.discovered.add(root)
        return state

    def crawl(self, state: CrawlState, *, on_event=None) -> Iterator[RawPage]:  # type: ignore[no-untyped-def]
        """Yield RawPage for each fetched public page. Mutates ``state`` for resumability."""
        emitted = 0
        while state.queued and emitted < self._config.max_pages:
            url, depth = state.queued.pop(0)
            if url in state.visited or depth > self._config.max_depth:
                continue
            if discovery.is_ignored(url, self._config) or not discovery.same_domain(
                url, self._config.allowed_domains
            ):
                state.visited.add(url)
                if on_event:
                    on_event("skip", url)
                continue

            html = self._fetch_with_retry(url)
            state.visited.add(url)
            if html is None:
                if on_event:
                    on_event("error", url)
                continue

            body, status, last_modified = html
            links, noindex = discovery.extract_links(body, url)
            # Enqueue newly-discovered internal links.
            for link in links:
                if (
                    link not in state.discovered
                    and discovery.same_domain(link, self._config.allowed_domains)
                    and not discovery.is_ignored(link, self._config)
                ):
                    state.discovered.add(link)
                    state.queued.append((link, depth + 1))

            if noindex:  # respect robots noindex — discovered for links but not ingested
                if on_event:
                    on_event("skip_noindex", url)
                continue

            page_type = discovery.classify(url, None, self._config)
            if page_type is PageType.IGNORED:
                continue

            emitted += 1
            if on_event:
                on_event("fetched", url)
            yield RawPage(
                url=url,
                canonical_url=url,
                html=body,
                page_type=page_type,
                depth=depth,
                fetched_at=self._now(),
                last_modified=last_modified,
                status=status,
            )

    def _fetch_with_retry(self, url: str):  # type: ignore[no-untyped-def]
        for attempt in range(1, self._config.max_retries + 1):
            try:
                return self._fetch(url)
            except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError):
                if attempt >= self._config.max_retries:
                    return None
                time.sleep(min(2**attempt * 0.2, 5.0))
        return None
