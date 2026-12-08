#!/usr/bin/env python3
"""The one entry point Hermes uses to change the site.

The agent does the creative part (editing files). This script does the parts
that must not depend on the agent behaving: syncing with GitHub, keeping edits
inside the allowed folders, running the hard gate, archiving, committing and
pushing. A push to main triggers .github/workflows/deploy.yml, which publishes.

    python scripts/site.py start [--brief TEXT]   sync to origin/main, print tonight's brief
    python scripts/site.py queue                  list queued briefs and open days
    python scripts/site.py schedule [DAYS]        the next DAYS nights (default 14), as markdown
    python scripts/site.py check                  run the hard gate only
    python scripts/site.py publish --theme        nightly: theme/ only, gate, archive, push
    python scripts/site.py publish --content -m MESSAGE
                                                  on request: content/, prompts/, theme/; gate, push

Exit 0 = done (or nothing to do). Exit 1 = failed, nothing pushed.
Exit 2 = refused: edits outside the allowed folders.
"""

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRANCH = "main"

# Folders an on-request edit may touch. Everything else (scripts/, .github/,
# pelicanconf.py, requirements.txt, archive/, CLAUDE.md) is the machinery and
# the gate itself, so it is changed by hand, not by the agent.
CONTENT_ALLOWED = ("content/", "prompts/", "theme/")


def today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def git(*args: str, check: bool = True, capture: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=check, text=True,
        capture_output=capture,
    )


def run_script(name: str, env: dict | None = None, args: tuple = ()) -> int:
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / name), *args],
        cwd=ROOT, env=dict(os.environ, **(env or {})),
    ).returncode


def changed_paths() -> list[str]:
    out = git("status", "--porcelain", "--untracked-files=all", capture=True).stdout
    paths = []
    for line in out.splitlines():
        path = line[3:]
        if " -> " in path:  # rename: check both sides
            paths.extend(path.split(" -> "))
        else:
            paths.append(path)
    return [p.strip('"') for p in paths]


def cmd_start(args: argparse.Namespace) -> int:
    if git("rev-parse", "--abbrev-ref", "HEAD", capture=True).stdout.strip() != BRANCH:
        git("checkout", BRANCH)

    if changed_paths():
        # A leftover from a run that failed its gate. Keep it recoverable
        # (git stash list) rather than deleting it, then start clean.
        label = f"site.py start {datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ}"
        git("stash", "push", "--include-untracked", "-m", label)
        print(f"Set aside leftover uncommitted changes as stash '{label}'.")

    git("fetch", "--quiet", "origin", BRANCH)
    unpushed = git("rev-list", "--count", f"origin/{BRANCH}..HEAD", capture=True).stdout.strip()
    if unpushed != "0":
        # Commits whose push failed. Keep them on a branch before resetting.
        keep = f"unpushed/{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"
        git("branch", keep)
        print(f"Kept {unpushed} unpushed commit(s) on branch '{keep}'.")
    git("reset", "--quiet", "--hard", f"origin/{BRANCH}")
    head = git("log", "-1", "--format=%h %s", capture=True).stdout.strip()
    print(f"In sync with origin/{BRANCH} at {head}.")

    env = {"PROMPT_OVERRIDE": args.brief} if args.brief else {}
    return run_script("select_prompt.py", env)


def cmd_queue(_: argparse.Namespace) -> int:
    return run_script("select_prompt.py", args=("--list",))


def cmd_schedule(args: argparse.Namespace) -> int:
    return run_script("select_prompt.py", args=("--schedule", str(args.days)))


def retire_queue_item(date: str) -> None:
    """Move tonight's queue item to prompts/done/ so the next one moves up.

    Only after the gate passed: a failed night leaves it at the head of the
    queue to be tried again.
    """
    plan_file = ROOT / ".tonight.json"
    try:
        plan = json.loads(plan_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    item = plan.get("queue_file") or ""
    if plan.get("date") != date or not item or not (ROOT / item).is_file():
        return
    done = ROOT / "prompts" / "done"
    done.mkdir(parents=True, exist_ok=True)
    git("mv", item, f"prompts/done/{date}-{Path(item).name}")
    print(f"Retired {item} to prompts/done/.")


def cmd_check(_: argparse.Namespace) -> int:
    return run_script("validate_theme.py")


def push() -> int:
    if git("push", "--quiet", "origin", BRANCH, check=False).returncode == 0:
        return 0
    # Someone else pushed meanwhile (e.g. a hand edit). Replay ours on top once.
    print("Push rejected; rebasing onto origin and retrying once.")
    if git("pull", "--quiet", "--rebase", "origin", BRANCH, check=False).returncode != 0:
        git("rebase", "--abort", check=False)
        print("ERROR: could not rebase onto origin/main. Nothing pushed.", file=sys.stderr)
        return 1
    if git("push", "--quiet", "origin", BRANCH, check=False).returncode != 0:
        print("ERROR: push failed. Nothing pushed.", file=sys.stderr)
        return 1
    return 0


def publish_theme() -> int:
    date = today()

    # Enforce "theme/ only": anything changed elsewhere is thrown away before
    # the gate runs, so it can neither go live nor be baked into the archive.
    stray = [p for p in changed_paths() if not p.startswith("theme/")]
    git("checkout", "HEAD", "--", ".", ":(exclude)theme")
    git("clean", "-fdq", "--", ".", ":(exclude)theme")
    if stray:
        print("Discarded edits outside theme/: " + ", ".join(stray))

    if not any(p.startswith("theme/") for p in changed_paths()):
        print("No theme changes. Nothing to publish; the site stays as it is.")
        return 0

    # The theme card must describe tonight's theme, not yesterday's.
    try:
        name = json.loads((ROOT / "theme" / "theme.json").read_text(encoding="utf-8")).get("name")
        earlier = sorted(p for p in (ROOT / "archive").glob("*/meta.json") if p.parent.name < date)
        last = json.loads(earlier[-1].read_text(encoding="utf-8")).get("name") if earlier else None
    except (OSError, ValueError):
        name = last = None
    if name and last and name.strip().lower() == last.strip().lower():
        print(f"GATE FAILED: theme/theme.json still names yesterday's theme ({name!r}). "
              "Describe tonight's theme. Nothing committed.", file=sys.stderr)
        return 1

    changelog = (ROOT / "theme" / "CHANGELOG.md").read_text(encoding="utf-8")
    if date not in changelog:
        print(f"WARNING: theme/CHANGELOG.md has no entry for {date}.")

    if run_script("validate_theme.py") != 0:
        print("GATE FAILED. Nothing committed; yesterday's theme stays live.", file=sys.stderr)
        return 1

    if run_script("snapshot.py", {"SNAPSHOT_DATE": date}) != 0:
        print("ERROR: snapshot failed. Nothing committed.", file=sys.stderr)
        return 1

    retire_queue_item(date)
    git("add", "theme/", "archive/", "prompts/")
    git("commit", "--quiet", "-m", f"Retheme {date}")
    if push() != 0:
        return 1
    print(f"Published retheme {date}. GitHub Pages deploys it in a minute or two.")
    return 0


def publish_content(message: str) -> int:
    paths = changed_paths()
    if not paths:
        print("Nothing changed. Nothing to publish.")
        return 0

    outside = [p for p in paths if not p.startswith(CONTENT_ALLOWED)]
    if outside:
        print("REFUSED: these edits are outside content/, prompts/ and theme/, "
              "which only Hamish changes by hand:\n  " + "\n  ".join(outside),
              file=sys.stderr)
        return 2

    if run_script("validate_theme.py") != 0:
        print("GATE FAILED. Nothing committed. Fix the edit and run publish again.",
              file=sys.stderr)
        return 1

    git("add", "--", *CONTENT_ALLOWED)
    git("commit", "--quiet", "-m", message)
    if push() != 0:
        return 1
    print("Published. GitHub Pages deploys it in a minute or two.")
    return 0


def cmd_publish(args: argparse.Namespace) -> int:
    if args.theme:
        return publish_theme()
    if not args.message:
        print("ERROR: publish --content needs -m MESSAGE", file=sys.stderr)
        return 1
    return publish_content(args.message)


def main() -> int:
    # Keep our lines in order with the child scripts' output when piped.
    sys.stdout.reconfigure(line_buffering=True)
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("start", help="sync to origin/main and print tonight's brief")
    p.add_argument("--brief", help="one-off design brief, used instead of prompts/")
    p.set_defaults(func=cmd_start)

    p = sub.add_parser("queue", help="list queued briefs and open days")
    p.set_defaults(func=cmd_queue)

    p = sub.add_parser("schedule", help="the next nights' briefs, as markdown")
    p.add_argument("days", nargs="?", type=int, default=14)
    p.set_defaults(func=cmd_schedule)

    p = sub.add_parser("check", help="run the hard gate only")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("publish", help="gate, commit and push")
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--theme", action="store_true", help="nightly retheme")
    mode.add_argument("--content", action="store_true", help="on-request edit")
    p.add_argument("-m", "--message", help="commit message (--content)")
    p.set_defaults(func=cmd_publish)

    args = parser.parse_args()
    try:
        return args.func(args)
    except subprocess.CalledProcessError as exc:
        print(f"ERROR: `{' '.join(exc.cmd)}` failed (exit {exc.returncode}). "
              "Nothing pushed.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
