"""HTML → structured content blocks (Phase 3.1). Stdlib ``html.parser`` only.

Parses page HTML into a list of :class:`ContentBlock` while SKIPPING boilerplate
(script/style/nav/header/footer/aside/form + elements whose role/class/id look like
navigation/menu/cookie/banner/ad/sidebar/breadcrumb/pagination). Keeps meaningful content:
headings, paragraphs, lists, tables, code, blockquotes, links, images.

A richer parser (lxml/readability) can replace this behind the same ``parse`` function later —
kept stdlib so ingestion runs offline with no extra dependencies.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from html import unescape
from html.parser import HTMLParser

from app.ingestion.models import BlockType, ContentBlock

# Tags whose entire subtree is boilerplate.
_SKIP_TAGS = {
    "script",
    "style",
    "nav",
    "header",
    "footer",
    "aside",
    "form",
    "noscript",
    "svg",
    "iframe",
    "button",
    "select",
    "input",
}
# HTML void elements have no end tag; they must NOT nest the skip-depth counter, or a
# boilerplate subtree containing images/inputs/brs leaks skip state onto the rest of the page.
_VOID_TAGS = {
    "img",
    "br",
    "hr",
    "input",
    "meta",
    "link",
    "source",
    "area",
    "base",
    "col",
    "embed",
    "param",
    "track",
    "wbr",
}
# Boilerplate signal in role/class/id. Matched against WHOLE class/id tokens (split on
# whitespace / - / _ and camelCase), NOT raw substrings — so real-world utility classes
# like "animate__animated", "fadeInUp", "heading", "shadow", "gradient" are not misread as
# ad/header boilerplate (the Phase 3.1 substring regex skipped their entire subtrees).
_BOILERPLATE_TOKENS = frozenset(
    {
        "nav",
        "menu",
        "footer",
        "header",
        "sidebar",
        "cookie",
        "consent",
        "banner",
        "advert",
        "ad",
        "ads",
        "promo",
        "breadcrumb",
        "pagination",
        "social",
        "share",
        "subscribe",
        "newsletter",
        "search",
        "widget",
        "modal",
        "popup",
        "skip",
    }
)
_TOKEN_SPLIT = re.compile(r"[\s_\-]+")
_CAMEL = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|\d+")


def _attr_tokens(value: str) -> set[str]:
    """Split a class/id attribute into whole, lowercased tokens (separators + camelCase)."""
    out: set[str] = set()
    for part in _TOKEN_SPLIT.split(value or ""):
        if not part:
            continue
        out.add(part.lower())
        for sub in _CAMEL.findall(part):
            out.add(sub.lower())
    return out


_HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}


class _ContentParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[ContentBlock] = []
        self.title: str | None = None
        self.lang: str | None = None
        self.canonical: str | None = None
        self.last_modified: str | None = None

        self._skip_depth = 0
        self._in_title = False
        self._buf: list[str] = []
        self._mode: str | None = None  # heading/paragraph/quote/code
        self._level = 0
        self._list_items: list[str] | None = None
        self._table: list[list[str]] | None = None
        self._row: list[str] | None = None
        self._cell: list[str] | None = None
        self._current_href: str | None = None

    # --- helpers ---
    def _attr(self, attrs, name):  # type: ignore[no-untyped-def]
        for k, v in attrs:
            if k == name:
                return v or ""
        return None

    def _is_boilerplate(self, attrs) -> bool:  # type: ignore[no-untyped-def]
        role = self._attr(attrs, "role") or ""
        cls = self._attr(attrs, "class") or ""
        _id = self._attr(attrs, "id") or ""
        if role in ("navigation", "banner", "contentinfo", "search", "complementary"):
            return True
        return bool((_attr_tokens(cls) | _attr_tokens(_id)) & _BOILERPLATE_TOKENS)

    def _flush(self) -> None:
        text = _collapse(" ".join(self._buf)).strip()
        self._buf = []
        if self._mode in ("paragraph", "quote", "heading") and text:
            btype = {
                "paragraph": BlockType.PARAGRAPH,
                "quote": BlockType.QUOTE,
                "heading": BlockType.HEADING,
            }[self._mode]
            self.blocks.append(
                ContentBlock(type=btype, text=text, level=self._level, href=self._current_href)
            )
        elif self._mode == "code" and text:
            self.blocks.append(ContentBlock(type=BlockType.CODE, text=text))
        self._mode = None
        self._level = 0
        self._current_href = None

    # --- HTMLParser callbacks ---
    def handle_starttag(self, tag, attrs):  # type: ignore[no-untyped-def]
        if self._skip_depth:
            if tag not in _VOID_TAGS:  # void tags have no matching endtag → don't nest
                self._skip_depth += 1
            return
        if tag in _SKIP_TAGS or self._is_boilerplate(attrs):
            if tag not in _VOID_TAGS:  # a void boilerplate element has no subtree to skip
                self._skip_depth = 1
            return
        if tag == "title":
            self._in_title = True
        elif tag == "html" and self.lang is None:
            self.lang = self._attr(attrs, "lang")
        elif tag == "link" and (self._attr(attrs, "rel") == "canonical"):
            self.canonical = self._attr(attrs, "href")
        elif tag == "meta":
            prop = (self._attr(attrs, "property") or self._attr(attrs, "name") or "").lower()
            if prop in ("article:modified_time", "last-modified", "og:updated_time"):
                self.last_modified = self._attr(attrs, "content")
        elif tag in _HEADINGS:
            self._flush()
            self._mode = "heading"
            self._level = int(tag[1])
        elif tag == "p":
            self._flush()
            self._mode = "paragraph"
        elif tag == "blockquote":
            self._flush()
            self._mode = "quote"
        elif tag in ("pre", "code") and self._mode != "code":
            self._flush()
            self._mode = "code"
        elif tag in ("ul", "ol"):
            self._flush()
            self._list_items = []
        elif tag == "li" and self._list_items is not None:
            self._buf = []
        elif tag == "table":
            self._flush()
            self._table = []
        elif tag == "tr" and self._table is not None:
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []
        elif tag == "a":
            self._current_href = self._attr(attrs, "href")
        elif tag == "img":
            alt = self._attr(attrs, "alt")
            src = self._attr(attrs, "src")
            if alt:
                self.blocks.append(
                    ContentBlock(type=BlockType.PARAGRAPH, text=f"![{alt}]({src or ''})")
                )

    def handle_endtag(self, tag):  # type: ignore[no-untyped-def]
        if self._skip_depth:
            self._skip_depth -= 1
            return
        if tag == "title":
            self._in_title = False
        elif (
            tag in _HEADINGS
            or tag in ("p", "blockquote")
            or (tag in ("pre", "code") and self._mode == "code")
        ):
            self._flush()
        elif tag == "li" and self._list_items is not None:
            item = _collapse(" ".join(self._buf)).strip()
            self._buf = []
            if item:
                self._list_items.append(item)
        elif tag in ("ul", "ol") and self._list_items is not None:
            if self._list_items:
                self.blocks.append(ContentBlock(type=BlockType.LIST, items=self._list_items))
            self._list_items = None
        elif tag in ("td", "th") and self._cell is not None and self._row is not None:
            self._row.append(_collapse(" ".join(self._cell)).strip())
            self._cell = None
        elif tag == "tr" and self._row is not None and self._table is not None:
            if any(self._row):
                self._table.append(self._row)
            self._row = None
        elif tag == "table" and self._table is not None:
            if self._table:
                self.blocks.append(ContentBlock(type=BlockType.TABLE, rows=self._table))
            self._table = None

    def handle_data(self, data):  # type: ignore[no-untyped-def]
        if self._skip_depth:
            return
        if self._in_title:
            self.title = (self.title or "") + data
            return
        if self._cell is not None:
            self._cell.append(data)
        elif self._list_items is not None or self._mode:
            self._buf.append(data)


def _collapse(text: str) -> str:
    return re.sub(r"\s+", " ", unescape(text))


@dataclass
class ParsedPage:
    title: str | None
    lang: str | None
    canonical: str | None
    last_modified: str | None
    blocks: list[ContentBlock]


def parse(html: str) -> ParsedPage:
    p = _ContentParser()
    p.feed(html)
    p._flush()
    return ParsedPage(
        title=_collapse(p.title or "").strip() or None,
        lang=(p.lang or None),
        canonical=p.canonical,
        last_modified=p.last_modified,
        blocks=p.blocks,
    )
