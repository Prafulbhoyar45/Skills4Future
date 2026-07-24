"""Link discovery, URL canonicalization, domain scoping, page-type classification (Phase 3.1).

Pure functions (stdlib ``urllib.parse`` + ``html.parser``). The crawler uses these to stay on
the skills4future.in domain, avoid duplicate/ignored URLs, and classify public page types.
Authenticated / PII pages are classified IGNORED and never fetched.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse, urlunparse

from app.ingestion.config import CrawlConfig
from app.ingestion.models import PageType

_TRACKING = re.compile(r"^(utm_|fbclid|gclid|ref|mc_)", re.I)


def canonicalize(url: str) -> str:
    """Deterministic canonical URL: lowercase host, drop fragment/tracking params/default port,
    strip trailing slash (except root) and ``index.html``."""
    parts = urlparse(url)
    scheme = (parts.scheme or "https").lower()
    host = parts.netloc.lower()
    host = re.sub(r":80$|:443$", "", host)
    path = re.sub(r"/index\.html?$", "/", parts.path) or "/"
    if len(path) > 1:
        path = path.rstrip("/")
    query = "&".join(
        q for q in sorted(parts.query.split("&")) if q and not _TRACKING.match(q.split("=")[0])
    )
    return urlunparse((scheme, host, path, "", query, ""))


def registrable(url: str) -> str:
    return urlparse(url).netloc.lower().split(":")[0]


def same_domain(url: str, allowed: tuple[str, ...]) -> bool:
    host = registrable(url)
    return any(host == d or host.endswith("." + d) for d in allowed)


def is_ignored(url: str, config: CrawlConfig) -> bool:
    parts = urlparse(url)
    if parts.scheme not in ("http", "https"):
        return True
    path = parts.path.lower()
    if any(path.startswith(p) or p in path for p in config.ignore_path_patterns):
        return True
    return bool(any(path.endswith(ext) for ext in config.ignore_extensions))


class _LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.hrefs: list[str] = []
        self._noindex = False

    def handle_starttag(self, tag, attrs):  # type: ignore[no-untyped-def]
        d = dict(attrs)
        if (
            tag == "meta"
            and (d.get("name", "").lower() == "robots")
            and "noindex" in (d.get("content") or "").lower()
        ):
            self._noindex = True
        if tag == "a" and d.get("href"):
            rel = (d.get("rel") or "").lower()
            if "nofollow" not in rel:
                self.hrefs.append(d["href"])

    @property
    def noindex(self) -> bool:
        return self._noindex


def extract_links(html: str, base_url: str) -> tuple[list[str], bool]:
    """Return (absolute canonical links, page_is_noindex)."""
    p = _LinkParser()
    p.feed(html)
    links = []
    for href in p.hrefs:
        if href.startswith(("mailto:", "tel:", "javascript:", "#")):
            continue
        links.append(canonicalize(urljoin(base_url, href)))
    return links, p.noindex


_KEYWORDS = [
    (PageType.FAQ, ("faq", "frequently-asked", "questions")),
    (PageType.CONTACT, ("contact", "reach-us", "get-in-touch")),
    (PageType.POLICY, ("policy", "privacy", "terms", "refund", "disclaimer")),
    (PageType.ELIGIBILITY, ("eligibility", "who-can-apply", "requirements")),
    (PageType.FOUNDATION_COURSE, ("foundation",)),
    (PageType.ADVANCED_COURSE, ("advanced",)),
    (PageType.ABOUT, ("about", "who-we-are", "our-story")),
    (PageType.COURSE, ("course", "training", "module", "curriculum", "program-details")),
    (PageType.PROGRAM, ("program", "programme")),
]


def classify(url: str, title: str | None, config: CrawlConfig) -> PageType:
    if is_ignored(url, config):
        return PageType.IGNORED
    path = urlparse(url).path.lower().rstrip("/")
    if path in ("", "/"):
        return PageType.HOMEPAGE
    haystack = f"{path} {(title or '').lower()}"
    for page_type, keys in _KEYWORDS:
        if any(k in haystack for k in keys):
            return page_type
    return PageType.STATIC


__all__ = ["canonicalize", "classify", "extract_links", "is_ignored", "registrable", "same_domain"]
