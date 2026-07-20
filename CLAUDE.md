# hamishwoodhouse.com — standing rules

This is a Pelican site whose **theme is redesigned every night** by an agent
(you, most likely) running in GitHub Actions. The words stay put; the design
does not.

## The one hard rule

**Edit files under `theme/` only.**

Never touch `content/`, `prompts/`, `archive/`, `scripts/`, `pelicanconf.py`,
`requirements.txt`, or `.github/`. The nightly workflow reverts everything
outside `theme/` before it validates, so edits elsewhere are silently thrown
away — you will have wasted the run.

## What must keep working

These templates must all continue to exist and render:

| Template | Becomes |
|---|---|
| `base.html` | the shell every page extends |
| `index.html` | `/` — intro (pulled from the `about` page) + post list |
| `article.html` | `/posts/<slug>/` |
| `page.html` | `/cv/`, `/about/` |
| `archives.html` | `/posts/` |
| `timeline.html` | `/timeline/` — the archive slider |

Also:

- Navigation keeps its four links: Home `/`, CV `/cv/`, Posts `/posts/`,
  Timeline `/timeline/`.
- Every URL is built as `{{ SITEURL }}/...`. Never hardcode a leading `/` or a
  domain — archived snapshots are built with `SITEURL=/archive/<date>` and
  hardcoded paths break them.
- The timeline page keeps its slider (`id="tl-slider"`), its iframe
  (`id="tl-frame"`), and its fetch of `archive/index.json`. Restyle it freely;
  do not remove its moving parts.
- Pelican template variables keep working: `article.content`, `page.content`,
  `article.locale_date`, `articles`, `dates`, `pages`.

## What you are free to do

Layout, typography, colour, texture, motion, and structure are all yours. Be
genuinely bold — the point of this site is that tomorrow looks nothing like
today. A timid redesign is a failed one.

Constraints on how, not what:

- **CSS-first.** Small amounts of vanilla JS are fine. No npm, no build step,
  no external requests — everything must be self-contained in `theme/static/`
  since the site is built by `pelican` alone and each archived day must render
  standalone forever.
- **System fonts, or fonts you generate.** No CDN or Google Fonts links: they
  are external requests, and archived days would rot when the link dies.
- **Responsive**, mobile-first. It must work at 360px and at 2560px.
- **WCAG AA contrast** for body text, and don't remove `:focus-visible`
  styling or the skip link.
- Respect `prefers-reduced-motion` if you add animation.

## Before you finish

Run the gate and get it clean:

```bash
python scripts/validate_theme.py
```

It checks the site builds, every page still exists, no raw `{{ }}` leaked, no
local asset references are broken, the nav survived, and the timeline still
functions. **A failure means nothing ships and yesterday's theme stays live**,
so iterate until it passes.

Then append one line to `theme/CHANGELOG.md`: the date and a one-sentence
description of the direction you took. Read the last several entries first and
don't repeat a recent direction.
