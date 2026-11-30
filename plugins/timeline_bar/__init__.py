"""Inject the floating theme-timeline bar into the built home page.

The bar lives here, outside theme/, so the nightly retheme cannot edit or
remove it: `site.py publish --theme` reverts anything outside theme/. It is
added to the rendered HTML after the theme has done its work, and renders
inside a Shadow DOM so the theme's CSS cannot restyle or hide it.

Skipped for archived snapshots (SITEURL=/archive/<date>): a past day must
render exactly as it was, and the live bar is what moves between days.
"""

import json
import logging
from pathlib import Path

from pelican import signals

log = logging.getLogger(__name__)

BAR = Path(__file__).with_name("bar.html")
MARKER = "<!-- timeline-bar -->"


def inject(pelican) -> None:
    siteurl = pelican.settings.get("SITEURL", "") or ""
    if "/archive/" in siteurl:
        return

    page = Path(pelican.output_path) / "index.html"
    if not page.is_file():
        log.warning("timeline_bar: no index.html to inject into")
        return

    html = page.read_text(encoding="utf-8")
    if MARKER in html:
        return

    bar = BAR.read_text(encoding="utf-8")
    bar = bar.replace("__TLB_BASE_JSON__", json.dumps(siteurl.rstrip("/")))
    bar = bar.replace("__TLB_BASE__", siteurl.rstrip("/"))
    snippet = f"{MARKER}\n{bar}\n"

    idx = html.lower().rfind("</body>")
    html = html[:idx] + snippet + html[idx:] if idx != -1 else html + snippet
    page.write_text(html, encoding="utf-8")


def register() -> None:
    signals.finalized.connect(inject)
