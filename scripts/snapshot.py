#!/usr/bin/env python3
"""Archive today's site as a standalone, browsable copy.

This is a *separate* Pelican build with SITEURL=/archive/<date> rather than a
copy of output/. A copy would carry links pointing at the live site, so every
archived day would silently render with today's CSS. Building it with its own
SITEURL means each snapshot resolves entirely within its own directory.

Recursion isn't possible here: the snapshot is built from content/, and
archive/ is only folded into the site by deploy.yml, at publish time.
"""

import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE = ROOT / "archive"
INDEX = ARCHIVE / "index.json"


def main() -> int:
    date = os.environ.get("SNAPSHOT_DATE") or datetime.now(timezone.utc).date().isoformat()
    dest = ARCHIVE / date

    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True, exist_ok=True)

    env = dict(os.environ, SITEURL=f"/archive/{date}")
    result = subprocess.run(
        [sys.executable, "-m", "pelican", "content",
         "-o", str(dest), "-s", str(ROOT / "pelicanconf.py")],
        cwd=ROOT,
        env=env,
    )
    if result.returncode != 0:
        print("ERROR: snapshot build failed", file=sys.stderr)
        return result.returncode

    # Rebuild the index from what's actually on disk rather than appending to
    # the old file — self-healing if a run half-failed or a day was deleted.
    days = sorted(
        p.name for p in ARCHIVE.iterdir()
        if p.is_dir() and not p.name.startswith(".")
    )
    INDEX.write_text(json.dumps(days, indent=0) + "\n", encoding="utf-8")

    print(f"Archived archive/{date} — {len(days)} day(s) in index")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
