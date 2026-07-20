# hamishwoodhouse.com

A static Pelican site whose **theme is rewritten every night by an AI agent**.
The content is markdown and stays put; the design is redone from a dated brief
while I sleep. Every day's build is archived and browsable at
[/timeline/](https://hamishwoodhouse.com/timeline/).

## How it works

```
02:00 UTC, nightly (.github/workflows/nightly-retheme.yml)
  ├─ scripts/select_prompt.py      → tonight's brief (dated file, else _master.md)
  ├─ claude-code-action            → rewrites theme/ per the brief + CLAUDE.md
  ├─ git confinement step          → reverts any change outside theme/
  ├─ scripts/validate_theme.py     → HARD GATE: fail = no commit = old theme stays
  ├─ scripts/snapshot.py           → standalone build into archive/<date>/
  └─ commit theme/ + archive/      → publish job reuses deploy.yml
```

- `deploy.yml` builds with Pelican, folds `archive/` into the output, adds the
  CNAME, and publishes to GitHub Pages.
- Failure anywhere = the workflow stops before the commit, so a broken redesign
  can never reach the live site.
- The agent's rules live in [CLAUDE.md](CLAUDE.md); briefs in
  [prompts/](prompts/README.md).

## One-time setup (manual, ~30 min)

Everything in the repo is ready; these are the steps only a human with the
accounts can do.

1. **Create the GitHub repo** — public (required for free Pages), e.g.
   `hamishwoodhouse.com`, and push this directory to `main`.
2. **API key** — console.anthropic.com → create a key → repo Settings →
   Secrets and variables → Actions → new secret `ANTHROPIC_API_KEY`.
3. **Claude GitHub App** — install on the repo: run `/install-github-app` from
   Claude Code inside the repo, or install manually at
   github.com/apps/claude. (Needed by `claude-code-action`.)
4. **Pages** — repo Settings → Pages → Source: **GitHub Actions**.
5. **First deploy** — Actions → Deploy → Run workflow. While DNS isn't live
   yet, set repo **variable** `SITE_URL` to `https://<username>.github.io/<repo>`
   so feed/meta URLs are honest during testing; delete the variable once the
   domain works.
6. **DNS** at the registrar:
   - Apex `A` records → `185.199.108.153`, `185.199.109.153`,
     `185.199.110.153`, `185.199.111.153`
   - `www` `CNAME` → `<username>.github.io`
7. **Custom domain** — Settings → Pages → Custom domain
   `hamishwoodhouse.com` → wait for the DNS check → tick **Enforce HTTPS**.
8. **Test the nightly job** — Actions → Nightly retheme → Run workflow
   (optionally type a `prompt_override`). Watch it retheme, validate,
   snapshot, commit, and deploy. Only then trust the cron.
9. **Replace the placeholder content** in `content/pages/about.md` and
   `content/pages/cv.md`.

### Knobs

| Where | What |
|---|---|
| repo variable `RETHEME_MODEL` | agent model (default `claude-sonnet-5`) |
| repo variable `SITE_URL` | build-time site URL override (testing only) |
| `prompts/YYYY-MM-DD.md` | brief for a specific night |
| workflow_dispatch `prompt_override` | ad-hoc brief for a manual run |

### Costs & guardrails

`--max-turns 30`, `timeout-minutes: 30`, and a `concurrency` group bound the
nightly spend; watch the Anthropic console for the first week. The nightly
commit also keeps the repo active, so GitHub won't disable the cron for
inactivity. If the archive ever gets heavy (years of snapshots), move old days
to a separate branch — nothing else needs changing.

## Local development

```bash
python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pelican content -o output -s pelicanconf.py
python -m http.server -d output 8000
```

`python scripts/validate_theme.py` runs the same gate the nightly job uses.
