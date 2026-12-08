# hamishwoodhouse.com

A static Pelican site whose **theme is rewritten every night by an AI agent**.
The content is markdown and stays put; the design is redone from a dated brief
while I sleep. Every night's theme is archived and browsable at
[/timeline/](https://hamishwoodhouse.com/timeline/).

## How it works

[Hermes](https://hermes-agent.nousresearch.com) on the VPS owns the site. It
keeps a working copy at `~/sites/hamishwoodhouse.com` (user `hermes`) and pushes
with a deploy key that can write to this repo only.

```
02:00 UTC, nightly (Hermes cron job "website-retheme")
  ├─ scripts/site.py start          → sync to origin/main, print tonight's brief
  ├─ Hermes                         → rewrites theme/ per the brief + CLAUDE.md
  └─ scripts/site.py publish --theme
       ├─ reverts any change outside theme/
       ├─ scripts/validate_theme.py → HARD GATE: fail = no commit = old theme stays
       ├─ scripts/snapshot.py       → copies tonight's theme into archive/<date>/
       └─ commit theme/ + archive/, push → .github/workflows/deploy.yml publishes
```

On request, in chat ("add a post about…", "update my CV"), Hermes edits
`content/`, `prompts/` or `theme/` and runs
`scripts/site.py publish --content -m "…"`, which refuses anything outside
those folders, runs the same gate, and pushes.

- `deploy.yml` runs on every push to `main`: it builds with Pelican, then
  `scripts/build_archive.py` renders today's content through every archived
  theme into `/archive/<date>/`, and publishes to GitHub Pages.
- **Words stay put, designs change:** `archive/` stores themes, never text, so
  a content edit shows up on every past day too.
- Failure anywhere = nothing is pushed, so a broken redesign can never reach
  the live site.
- The floating date slider on the home page is the one fixed element:
  `plugins/timeline_bar/` injects it into the built home page, outside
  `theme/`, so the nightly agent can't change it. Sliding back overlays that
  day's archived site full-screen; the newest stop is the live site.
- The agent's rules live in [CLAUDE.md](CLAUDE.md); briefs in
  [prompts/](prompts/README.md). The script, the gate, `.github/` and
  `pelicanconf.py` are changed by hand only.

## Hosting and domain

- GitHub Pages, Source: **GitHub Actions**, custom domain `hamishwoodhouse.com`
  with **Enforce HTTPS**.
- DNS for the apex: `A` records `185.199.108.153`, `185.199.109.153`,
  `185.199.110.153`, `185.199.111.153`; `www` is a `CNAME` to
  `hwoodhouse.github.io`. Leave the MX and SPF records alone.
- While the site is served from `hwoodhouse.github.io/hamishwoodhouse.com`,
  the repo **variable** `SITE_URL` must hold that URL. Delete it once the
  custom domain works, then re-run Deploy.

### Knobs

| Where | What |
|---|---|
| `prompts/queue/*.md` | queued briefs, run in order ([how](prompts/README.md)) |
| `prompts/YYYY-MM-DD.md` | brief for a specific night |
| `prompts/_master.md` | defaults (model, budget, structure) + the open-night brief |
| Hermes chat | ad-hoc brief, or "skip tonight" |
| Hermes cron job `website-retheme` | schedule and model for the nightly run |
| repo variable `SITE_URL` | build-time site URL override (github.io only) |

### If something breaks

- `ssh vps`, then `cd ~/sites/hamishwoodhouse.com && .venv/bin/python scripts/site.py check`
  reproduces the gate.
- A failed night leaves its edits in the working copy; the next
  `site.py start` sets them aside (`git stash list`) and starts clean.
- Pushing by hand from anywhere else is fine: `site.py` rebases onto it.

## Local development

```bash
python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pelican content -o output -s pelicanconf.py
python scripts/build_archive.py output          # past days, for the timeline
python -m http.server -d output 8000
```

`python scripts/validate_theme.py` runs the same gate the nightly job uses.
Its phone-width check (main pages at 360px, no sideways scroll) needs
Playwright: `pip install playwright && playwright install chromium`. Without
it the check is skipped with a warning, not failed.
