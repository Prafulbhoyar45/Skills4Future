"""Ingestion test fixtures (Phase 3.1). In-memory site — NO network.

Provides a small fake skills4future.in with boilerplate + meaningful content, internal links,
an ignored login page, and an external link, plus a ``fetch`` function the crawler uses instead
of urllib (so the whole pipeline runs offline/deterministically).
"""

from __future__ import annotations

import pytest

ROOT = "https://skills4future.in"

_BOILERPLATE_HEADER = """
<header><nav class="main-menu"><a href="/">Home</a><a href="/login">Login</a>
<a href="/about">About</a><a href="/faq">FAQ</a></nav></header>
<div class="cookie-banner">We use cookies. Accept all cookies.</div>
"""
_FOOTER = """<footer><p>© 2026 Skills4Future. All rights reserved.</p>
<div class="social"><a href="https://twitter.com/x">Twitter</a></div></footer>"""


def _page(title: str, body: str, *, canonical: str) -> str:
    return f"""<!doctype html><html lang="en"><head><title>{title}</title>
<link rel="canonical" href="{canonical}"/></head><body>
{_BOILERPLATE_HEADER}
<main>{body}</main>
{_FOOTER}
<script>console.log('tracking')</script></body></html>"""


PAGES: dict[str, str] = {
    f"{ROOT}/": _page(
        "Skills4Future Program",
        """<h1>Skills4Future</h1>
        <p>The Skills4Future program prepares learners for future-ready careers.</p>
        <h2>Why join</h2>
        <ul><li>Industry-aligned training</li><li>Certification</li><li>Mentorship</li></ul>
        <p>Explore our <a href="/foundation">Foundation Course</a> and
        <a href="/advanced">Advanced Course</a>, read the <a href="/faq">FAQ</a>
        (also at <a href="/faqs">FAQs</a>), and review our
        <a href="/privacy-policy">privacy policy</a>.
        Members can visit the <a href="/dashboard">dashboard</a> (private).</p>""",
        canonical=f"{ROOT}/",
    ),
    f"{ROOT}/foundation": _page(
        "Foundation Course",
        """<h1>Foundation Course</h1>
        <p>The Foundation Course covers core digital and green skills over 12 weeks.</p>
        <h2>Eligibility</h2><p>Open to students aged 18+ who have completed secondary school.</p>
        <h2>Modules</h2>
        <table><tr><th>Module</th><th>Duration</th></tr>
        <tr><td>Digital Literacy</td><td>3 weeks</td></tr>
        <tr><td>Sustainability</td><td>4 weeks</td></tr></table>""",
        canonical=f"{ROOT}/foundation",
    ),
    f"{ROOT}/advanced": _page(
        "Advanced Course",
        """<h1>Advanced Course</h1>
        <p>The Advanced Course builds specialist skills over 16 weeks with a capstone project.</p>
        <h2>Prerequisites</h2><p>Completion of the Foundation Course is required.</p>""",
        canonical=f"{ROOT}/advanced",
    ),
    f"{ROOT}/faq": _page(
        "Frequently Asked Questions",
        """<h1>FAQ</h1>
        <h2>How much does it cost?</h2><p>The program is fully funded for eligible students.</p>
        <h2>How do I apply?</h2><p>Applications open twice a year via the program office.</p>""",
        canonical=f"{ROOT}/faq",
    ),
    f"{ROOT}/privacy-policy": _page(
        "Privacy Policy",
        """<h1>Privacy Policy</h1>
        <p>This policy explains how the Skills4Future program handles participant
        data and consent.</p>""",
        canonical=f"{ROOT}/privacy-policy",
    ),
    # Duplicate content of the FAQ under a different URL (content dedup should catch it).
    f"{ROOT}/faqs": _page(
        "Frequently Asked Questions",
        """<h1>FAQ</h1>
        <h2>How much does it cost?</h2><p>The program is fully funded for eligible students.</p>
        <h2>How do I apply?</h2><p>Applications open twice a year via the program office.</p>""",
        canonical=f"{ROOT}/faqs",
    ),
}


@pytest.fixture
def fake_fetch():
    def _fetch(url: str):
        # login/dashboard should never be requested (ignored before fetch); guard anyway.
        if "/login" in url or "/dashboard" in url:
            raise AssertionError(f"authenticated page fetched: {url}")
        html = PAGES.get(url) or PAGES.get(url.rstrip("/")) or PAGES.get(url + "/")
        if html is None:
            raise OSError(f"404 {url}")
        return html, 200, None

    return _fetch
