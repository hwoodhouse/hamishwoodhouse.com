#!/usr/bin/env python3
"""Render today's content through every archived theme.

    python scripts/build_archive.py OUTPUT_DIR

For each archive/<date>/ (a night's theme), builds the site into
OUTPUT_DIR/archive/<date>/ with SITEURL=/archive/<date>, then writes
OUTPUT_DIR/archive/index.json listing the days that built, and
OUTPUT_DIR/archive/themes.json with each day's meta.json (for the theme card). The words always
come from content/, so every day shows the same text in that night's design.

A day whose theme no longer builds with current content is skipped with a
warning rather than failing the deploy; it is left out of the index.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE = ROOT / "archive"


def days() -> list[str]:
    return sorted(
        p.name for p in ARCHIVE.iterdir()
        if p.is_dir() and not p.name.startswith(".") and (p / "templates").is_dir()
    ) if ARCHIVE.is_dir() else []


def build(day: str, out: Path) -> bool:
    dest = out / "archive" / day
    if dest.exists():
        shutil.rmtree(dest)
    proc = subprocess.run(
        [sys.executable, "-m", "pelican", "content",
         "-o", str(dest), "-s", str(ROOT / "pelicanconf.py"),
         "-t", str(ARCHIVE / day), "-q"],
        cwd=ROOT, env=dict(os.environ, SITEURL=f"/archive/{day}"),
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        tail = (proc.stdout + proc.stderr).strip()[-1500:]
        print(f"WARNING: archive/{day} did not build; skipped.\n{tail}", file=sys.stderr)
        shutil.rmtree(dest, ignore_errors=True)
        return False
    return True


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__.strip().splitlines()[2].strip(), file=sys.stderr)
        return 2
    out = Path(sys.argv[1]).resolve()
    built = [d for d in days() if build(d, out)]
    (out / "archive").mkdir(parents=True, exist_ok=True)
    (out / "archive" / "index.json").write_text(json.dumps(built, indent=0) + "\n", encoding="utf-8")

    # Name, summary, model and tokens per day, for the theme card.
    themes = {}
    for day in built:
        try:
            themes[day] = json.loads((ARCHIVE / day / "meta.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    (out / "archive" / "themes.json").write_text(
        json.dumps(themes, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Archived days built: {len(built)} of {len(days())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
