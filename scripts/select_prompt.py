#!/usr/bin/env python3
"""Pick tonight's design brief.

Precedence: a workflow_dispatch override, then prompts/<today>.md, then
prompts/_master.md. Writes `file=` and `date=` to $GITHUB_OUTPUT so the
workflow can hand the path to the agent.
"""

import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPTS = ROOT / "prompts"


def main() -> int:
    today = datetime.now(timezone.utc).date().isoformat()
    override = os.environ.get("PROMPT_OVERRIDE", "").strip()

    if override:
        # Written, not passed inline, so a multi-line brief survives intact.
        # Gitignored — the commit step only stages theme/ and archive/ anyway.
        chosen = PROMPTS / "_override.md"
        chosen.write_text(override + "\n", encoding="utf-8")
        source = "workflow_dispatch override"
    elif (PROMPTS / f"{today}.md").exists():
        chosen = PROMPTS / f"{today}.md"
        source = f"dated brief for {today}"
    elif (PROMPTS / "_master.md").exists():
        chosen = PROMPTS / "_master.md"
        source = "master brief"
    else:
        print("ERROR: no brief found — expected prompts/_master.md", file=sys.stderr)
        return 1

    rel = chosen.relative_to(ROOT).as_posix()
    print(f"Using {source}: {rel}")
    print("-" * 60)
    print(chosen.read_text(encoding="utf-8").strip())
    print("-" * 60)

    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as fh:
            fh.write(f"file={rel}\n")
            fh.write(f"date={today}\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
