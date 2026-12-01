#!/usr/bin/env python3
"""Pick tonight's design brief and print the run plan.

Precedence (first match wins):
  1. a one-off brief from chat     site.py start --brief "..."
  2. a dated brief                 prompts/<today>.md
  3. the queue (unless tonight is an open night)
                                   oldest eligible prompts/queue/*.md
  4. an open night                 prompts/_master.md

Every brief may start with a front-matter block of `key: value` lines between
`---` markers. Missing keys fall back to the defaults in _master.md, then to
the built-in DEFAULTS below. See prompts/README.md for the keys.

Writes the plan to .tonight.json (gitignored) so `site.py publish --theme`
knows which queue item to retire. `--list` prints the queue without picking.
"""

import hashlib
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPTS = ROOT / "prompts"
QUEUE = PROMPTS / "queue"
MASTER = PROMPTS / "_master.md"
PLAN = ROOT / ".tonight.json"

DEFAULTS = {
    "model": "default",       # default | rotate | <model id>
    "models": "",             # rotation pool for model: rotate
    "budget": "medium",       # small | medium | large
    "max_tokens": "",         # optional hard cap, if the runner supports one
    "structure": "free",      # free | keep | <instructions>
    "open_days": "",          # weekdays that are always open nights, e.g. Sun
    "not_before": "",         # queue items: earliest date to run
    "open_model": "rotate",   # open nights only
    "open_budget": "large",   # open nights only
}

BUDGETS = {
    "small": "Small budget: restyle mostly in CSS; touch templates only where needed. One pass.",
    "medium": "Medium budget: CSS and template changes; one review pass before publishing.",
    "large": "Large budget: rebuild freely. Sketch two or three directions first, pick the "
             "strongest, then build it and review it at 360px and desktop before publishing.",
}

STRUCTURES = {
    "free": "Structure: free. Change layout and template structure as much as the idea needs.",
    "keep": "Structure: keep. Keep the current page structure; change the look only.",
}

WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def parse(path: Path) -> tuple[dict, str]:
    """Split `---` front matter (key: value lines, # comments) from the body."""
    text = path.read_text(encoding="utf-8")
    meta: dict[str, str] = {}
    m = re.match(r"\A---\s*\n(.*?)\n---\s*\n?", text, re.DOTALL)
    if m:
        for line in m.group(1).splitlines():
            line = line.split(" #")[0].strip()
            if not line or line.startswith("#") or ":" not in line:
                continue
            key, value = line.split(":", 1)
            meta[key.strip().lower()] = value.strip()
        text = text[m.end():]
    return meta, text.strip()


def seeded(today: str, salt: str, n: int) -> int:
    """Deterministic pick for a date, so re-running start gives the same plan."""
    return int(hashlib.sha256(f"{today}:{salt}".encode()).hexdigest(), 16) % n


def wildcard(body: str, today: str) -> tuple[str, str]:
    """Pull the bullets under '## Wildcards' out of the body; pick one."""
    m = re.search(r"^## Wildcards\s*\n(.*?)(?=^## |\Z)", body, re.DOTALL | re.MULTILINE)
    if not m:
        return body, ""
    items = [l.strip()[2:].strip() for l in m.group(1).splitlines() if l.strip().startswith("- ")]
    body = (body[:m.start()] + body[m.end():]).strip()
    return body, (items[seeded(today, "wildcard", len(items))] if items else "")


def queue_items(today: str) -> list[tuple[Path, dict, str, bool]]:
    items = []
    for path in sorted(QUEUE.glob("*.md")) if QUEUE.is_dir() else []:
        if path.name.startswith("_"):
            continue
        meta, body = parse(path)
        nb = meta.get("not_before", "")
        items.append((path, meta, body, not nb or nb <= today))
    return items


def is_open_day(today: str, open_days: str) -> bool:
    days = {d.strip().lower()[:3] for d in open_days.split(",") if d.strip()}
    return WEEKDAYS[date.fromisoformat(today).weekday()] in days


def choose(day: str, queue: list, master_meta: dict, master_body: str,
           defaults: dict, override: str = "") -> tuple[str, dict, str, Path | None]:
    """The brief for `day`: (source, meta, body, queue path or None)."""
    dated = PROMPTS / f"{day}.md"
    ready = [q for q in queue if not q[1].get("not_before") or q[1]["not_before"] <= day]
    open_day = is_open_day(day, defaults["open_days"])
    if override:
        return "one-off brief from chat", {}, override, None
    if dated.exists():
        meta, body = parse(dated)
        return f"dated brief prompts/{dated.name}", meta, body, None
    if ready and not open_day:
        path, meta, body, _ = ready[0]
        return f"queue item prompts/queue/{path.name}", meta, body, path
    # Open night: open_* keys in _master.md override the defaults.
    meta = {k[5:]: v for k, v in master_meta.items()
            if k.startswith("open_") and k != "open_days" and v}
    return ("open night (prompts/_master.md)" + (" — weekly open day" if open_day and ready else ""),
            meta, master_body, None)


def resolve(day: str, defaults: dict, meta: dict, body: str) -> tuple[dict, str, str]:
    """Apply defaults, the model rotation and the wildcard: (plan, body, wildcard)."""
    plan = {**defaults, **meta}
    body, card = wildcard(body, day)
    pool = [m.strip() for m in plan["models"].split(",") if m.strip()]
    if plan["model"] == "rotate":
        plan["model"] = pool[seeded(day, "model", len(pool))] if pool else "default"
    if plan["budget"] not in BUDGETS:
        plan["budget"] = "medium"
    return plan, body, card


def schedule(start: str, days: int, queue: list, master_meta: dict, master_body: str,
             defaults: dict) -> str:
    """Markdown list of the next `days` nights, as things stand now."""
    remaining = list(queue)
    lines = []
    for i in range(days):
        day = (date.fromisoformat(start) + timedelta(days=i)).isoformat()
        source, meta, body, path = choose(day, remaining, master_meta, master_body, defaults)
        if path is not None:
            remaining = [q for q in remaining if q[0] != path]
        plan, body, card = resolve(day, defaults, meta, body)
        what = plan.get("title") or first_line(body) or "—"
        kind = source.split(" (")[0].split(" prompts/")[0]
        extra = f" · wildcard: {card}" if card else ""
        weekday = date.fromisoformat(day).strftime("%a")
        lines.append(f"- **{weekday} {day}** — {kind}: {what}  \n"
                     f"  model `{plan['model']}` · budget {plan['budget']} · structure {plan['structure']}{extra}")
    left = len(remaining)
    lines.append(f"\n{left} queued brief(s) still waiting after these {days} nights."
                 if left else "\nQueue runs out within this window; later nights are open nights.")
    return "\n".join(lines)


def first_line(body: str) -> str:
    for line in body.splitlines():
        line = line.strip().lstrip("#").strip()
        if line:
            return line[:80]
    return ""


def main() -> int:
    today = os.environ.get("SNAPSHOT_DATE") or datetime.now(timezone.utc).date().isoformat()
    master_meta, master_body = parse(MASTER) if MASTER.exists() else ({}, "")
    defaults = {**DEFAULTS, **master_meta}
    queue = queue_items(today)

    if "--schedule" in sys.argv:
        # The nightly run happens shortly after 02:00 UTC, so after that the
        # next run is tomorrow's.
        now = datetime.now(timezone.utc)
        start = os.environ.get("SNAPSHOT_DATE") or (
            now.date() if now.hour < 2 else now.date() + timedelta(days=1)).isoformat()
        idx = sys.argv.index("--schedule")
        days = int(sys.argv[idx + 1]) if len(sys.argv) > idx + 1 and sys.argv[idx + 1].isdigit() else 14
        print(f"Upcoming nights from {start} (updated {now:%Y-%m-%d %H:%M} UTC)\n")
        print(schedule(start, days, queue, master_meta, master_body, defaults))
        return 0

    if "--list" in sys.argv:
        print(f"Queue ({len(queue)}), runs top to bottom:")
        for path, meta, _, ready in queue:
            when = "ready" if ready else f"waits until {meta.get('not_before')}"
            print(f"  {path.name:40} {meta.get('title', '')[:40]:40} {when}")
        if not queue:
            print("  (empty: every night is an open night)")
        print(f"Open days: {defaults['open_days'] or 'none'} (set in _master.md)")
        return 0

    override = os.environ.get("PROMPT_OVERRIDE", "").strip()
    if not override and not MASTER.exists() and not (PROMPTS / f"{today}.md").exists() and not queue:
        print("ERROR: no brief found — expected prompts/_master.md", file=sys.stderr)
        return 1
    ready = [q for q in queue if q[3]]
    source, meta, body, path = choose(today, queue, master_meta, master_body, defaults, override)
    queue_file = path.relative_to(ROOT).as_posix() if path else ""

    plan, body, card = resolve(today, defaults, meta, body)
    model, budget = plan["model"], plan["budget"]
    structure = STRUCTURES.get(plan["structure"], f"Structure: {plan['structure']}")

    record = {
        "date": today, "source": source, "queue_file": queue_file,
        "title": plan.get("title", ""), "model": model, "budget": budget,
        "max_tokens": plan["max_tokens"], "structure": plan["structure"], "wildcard": card,
    }
    PLAN.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")

    print(f"Tonight ({today}): {source}")
    print(f"  model:      {model}" + ("" if model != "default" else "  (whatever the runner is set to)"))
    print(f"  budget:     {budget}" + (f", max_tokens {plan['max_tokens']}" if plan["max_tokens"] else ""))
    print(f"  structure:  {plan['structure']}")
    if card:
        print(f"  wildcard:   {card}")
    pending = len(ready) - (1 if queue_file else 0)
    print(f"  queue:      {pending} more ready after tonight")
    print("-" * 60)
    print(body)
    print()
    print(BUDGETS[budget])
    print(structure)
    if card:
        print(f"Wildcard constraint for tonight: {card}")
    print("-" * 60)
    print("Changelog line: `- DATE — [model you actually ran on · brief source] — direction`.")

    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as fh:
            fh.write(f"date={today}\nmodel={model}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
