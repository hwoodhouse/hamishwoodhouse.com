#!/usr/bin/env python3
"""Hard gate for the nightly retheme.

The agent is free to make the site look like anything. This checks it is still
a *working site*: that it builds, that every page still exists, that nothing
leaked raw template syntax, that assets resolve, and that the timeline still
functions. Any failure means the workflow stops before committing, so the
previous night's theme stays live.

Exit 0 = safe to publish. Exit 1 = do not commit.
"""

import re
import shutil
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / ".validate-output"

REQUIRED_PAGES = {
    "home": "index.html",
    "CV": "cv/index.html",
    "posts index": "posts/index.html",
    "timeline": "timeline/index.html",
}

REQUIRED_NAV = ["/", "/cv/", "/posts/", "/timeline/"]

# Elements whose closing tag HTML does not let you omit. Tags like <p> and <li>
# are excluded deliberately — omitting those is legal and would false-positive.
BALANCED = {
    "html", "head", "body", "div", "section", "article", "main", "nav",
    "header", "footer", "aside", "ul", "ol", "a", "button", "form", "table",
    "style", "script", "iframe", "figure", "blockquote", "pre", "span",
    "h1", "h2", "h3", "h4", "h5", "h6", "title", "time", "label", "select",
}

VOID = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}

EXTERNAL = ("http://", "https://", "//", "mailto:", "tel:", "data:", "javascript:")

failures: list[str] = []
notes: list[str] = []


def fail(msg: str) -> None:
    failures.append(msg)


class Balance(HTMLParser):
    """Tracks open/close pairs for tags that must be explicitly closed."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.problems: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in VOID or tag not in BALANCED:
            return
        self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag not in BALANCED or tag in VOID:
            return
        if tag in self.stack:
            # Anything still open above this tag was never closed.
            while self.stack:
                open_tag = self.stack.pop()
                if open_tag == tag:
                    break
                self.problems.append(f"<{open_tag}> never closed")
        else:
            self.problems.append(f"stray </{tag}>")


def build() -> bool:
    if BUILD.exists():
        shutil.rmtree(BUILD)
    proc = subprocess.run(
        [sys.executable, "-m", "pelican", "content",
         "-o", str(BUILD), "-s", str(ROOT / "pelicanconf.py")],
        cwd=ROOT, capture_output=True, text=True,
    )
    if proc.returncode != 0:
        tail = (proc.stdout + proc.stderr).strip()[-3000:]
        fail(f"pelican build failed (exit {proc.returncode}):\n{tail}")
        return False
    return True


def check_required_pages() -> None:
    for label, rel in REQUIRED_PAGES.items():
        if not (BUILD / rel).is_file():
            fail(f"{label} page missing — expected {rel}")

    articles = list((BUILD / "posts").glob("*/index.html"))
    if not articles:
        fail("no article pages were generated")
    else:
        notes.append(f"{len(articles)} article page(s)")


def check_templates_rendered(html: str, rel: str) -> None:
    # Raw Jinja syntax in the output means a template was mangled.
    for pattern, what in ((r"\{\{.*?\}\}", "{{ }}"), (r"\{%.*?%\}", "{% %}")):
        hit = re.search(pattern, html, re.DOTALL)
        if hit:
            snippet = hit.group(0)[:80].replace("\n", " ")
            fail(f"{rel}: unrendered template syntax {what} — {snippet!r}")
            return


def check_markup(html: str, rel: str) -> None:
    parser = Balance()
    try:
        parser.feed(html)
        parser.close()
    except Exception as exc:  # pragma: no cover - html.parser is lenient
        fail(f"{rel}: HTML failed to parse — {exc}")
        return
    for problem in parser.problems[:3]:
        fail(f"{rel}: malformed markup — {problem}")
    for leftover in parser.stack[:3]:
        fail(f"{rel}: malformed markup — <{leftover}> never closed")


def check_assets(html: str, page: Path, rel: str) -> None:
    refs = re.findall(r'(?:href|src)\s*=\s*["\']([^"\']+)["\']', html)
    for ref in refs:
        target = ref.split("#")[0].split("?")[0].strip()
        if not target or target.startswith(EXTERNAL):
            continue
        if target.startswith("/"):
            path = BUILD / target.lstrip("/")
        else:
            path = page.parent / target
        if path.is_file():
            continue
        if path.is_dir() and (path / "index.html").is_file():
            continue
        fail(f"{rel}: broken local reference — {ref}")


def check_nav(html: str, rel: str) -> None:
    for link in REQUIRED_NAV:
        if f'href="{link}"' not in html:
            fail(f"{rel}: navigation lost its link to {link}")


def check_css() -> None:
    stylesheets = list((BUILD / "theme").rglob("*.css")) if (BUILD / "theme").exists() else []
    if not stylesheets:
        fail("no CSS files were generated under theme/")
        return
    non_empty = [c for c in stylesheets if c.stat().st_size > 0]
    if not non_empty:
        fail("stylesheet(s) present but empty")
    else:
        total = sum(c.stat().st_size for c in non_empty)
        notes.append(f"{len(non_empty)} stylesheet(s), {total:,} bytes")


def check_timeline() -> None:
    """The timeline is the whole point of the archive — guard its moving parts."""
    page = BUILD / "timeline/index.html"
    if not page.is_file():
        return  # already reported by check_required_pages
    html = page.read_text(encoding="utf-8", errors="replace")
    for needle, what in (
        ('id="tl-slider"', "date slider"),
        ('id="tl-frame"', "archive iframe"),
        ("archive/index.json", "archive index fetch"),
    ):
        if needle not in html:
            fail(f"timeline page lost its {what} ({needle})")


def check_home_portrait() -> None:
    """The home page header shows Hamish's portrait (see CLAUDE.md)."""
    page = BUILD / "index.html"
    if page.is_file() and "images/portrait.jpg" not in page.read_text(encoding="utf-8", errors="replace"):
        fail("home page lost the portrait (images/portrait.jpg), "
             "which goes circle-cropped left of the name in the header")


def check_home_timeline_bar() -> None:
    """plugins/timeline_bar injects the floating bar; make sure it landed."""
    page = BUILD / "index.html"
    if not page.is_file():
        return  # already reported by check_required_pages
    html = page.read_text(encoding="utf-8", errors="replace")
    for needle, what in (
        ("<!-- timeline-bar -->", "injected timeline bar"),
        ('id="tlb-slider"', "floating timeline slider"),
        ('id="tlb-frame"', "floating timeline overlay"),
        ("archive/index.json", "archive index fetch"),
    ):
        if needle not in html:
            fail(f"home page lost its {what} ({needle}) — the "
                 "timeline_bar plugin in pelicanconf.py must stay enabled")


def check_archive() -> None:
    """Render current content through every archived theme. Not fatal: a day
    that no longer builds is skipped at deploy, but say so loudly."""
    out = BUILD / ".archive-check"
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build_archive.py"), str(out)],
        cwd=ROOT, capture_output=True, text=True,
    )
    if proc.stderr.strip():
        print(proc.stderr.strip(), file=sys.stderr)
    last = (proc.stdout.strip().splitlines() or ["archive build gave no output"])[-1]
    notes.append(last)
    shutil.rmtree(out, ignore_errors=True)


def main() -> int:
    if not build():
        report()
        return 1

    pages = sorted(BUILD.rglob("*.html"))
    if not pages:
        fail("build produced no HTML at all")

    for page in pages:
        rel = page.relative_to(BUILD).as_posix()
        html = page.read_text(encoding="utf-8", errors="replace")
        check_templates_rendered(html, rel)
        check_markup(html, rel)
        check_assets(html, page, rel)

    check_required_pages()
    check_css()
    check_timeline()
    check_home_timeline_bar()
    check_home_portrait()

    # Nav only has to survive on the main pages; article pages inherit it.
    for rel in ("index.html", "timeline/index.html"):
        page = BUILD / rel
        if page.is_file():
            check_nav(page.read_text(encoding="utf-8", errors="replace"), rel)

    check_archive()

    notes.append(f"{len(pages)} HTML page(s) checked")
    report()
    return 1 if failures else 0


def report() -> None:
    if notes:
        print("Checked: " + "; ".join(notes))
    if failures:
        print(f"\nFAILED — {len(failures)} problem(s):\n", file=sys.stderr)
        for item in failures:
            print(f"  * {item}", file=sys.stderr)
        print("\nTheme will not be published.", file=sys.stderr)
    else:
        print("\nPASSED — theme is safe to publish.")


if __name__ == "__main__":
    raise SystemExit(main())
