#!/usr/bin/env python3
"""Archive tonight's *theme* (not the built site).

archive/<date>/ holds a copy of theme/templates and theme/static as they were
that night, plus meta.json (name, summary, model, tokens, brief) for the theme
card. The words live in content/ and are never archived: at deploy time
scripts/build_archive.py renders today's content through every archived theme,
so each past day shows the current text in that day's design.
"""

import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME = ROOT / "theme"
ARCHIVE = ROOT / "archive"
INDEX = ARCHIVE / "index.json"
PARTS = ("templates", "static")
PLAN = ROOT / ".tonight.json"


def write_meta(date: str, dest: Path) -> None:
    """Save theme/theme.json (name, summary, model, tokens) with the day,
    plus which brief it was built from, for the theme card on the site."""
    try:
        meta = json.loads((THEME / "theme.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        meta = {}
    try:
        plan = json.loads(PLAN.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        plan = {}
    if plan.get("date") != date:
        plan = {}
    source = plan.get("source", "")
    kind = source.split(" (")[0].split(" prompts/")[0] if source else ""
    brief = " · ".join(x for x in (kind.capitalize(), plan.get("title", "")) if x) or None
    out = {
        "date": date,
        "name": meta.get("name"),
        "summary": meta.get("summary"),
        "model": meta.get("model") or (plan.get("model") if plan.get("model") not in (None, "", "default") else None),
        "tokens": meta.get("tokens"),
        "brief": brief,
    }
    (dest / "meta.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    date = os.environ.get("SNAPSHOT_DATE") or datetime.now(timezone.utc).date().isoformat()
    dest = ARCHIVE / date

    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    for part in PARTS:
        src = THEME / part
        if not src.is_dir():
            print(f"ERROR: theme/{part} missing; nothing archived", file=sys.stderr)
            shutil.rmtree(dest)
            return 1
        shutil.copytree(src, dest / part)
    write_meta(date, dest)

    # Rebuild the index from what's actually on disk rather than appending to
    # the old file — self-healing if a run half-failed or a day was deleted.
    days = sorted(
        p.name for p in ARCHIVE.iterdir()
        if p.is_dir() and not p.name.startswith(".")
    )
    INDEX.write_text(json.dumps(days, indent=0) + "\n", encoding="utf-8")

    print(f"Archived theme as archive/{date} — {len(days)} day(s) in index")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
