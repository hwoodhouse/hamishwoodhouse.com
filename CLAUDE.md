# hamishwoodhouse.com — standing rules

This is a Pelican site whose **theme is redesigned every night** by an agent
(you, most likely: Hermes, on the VPS). The words stay put; the design does
not. Every change goes live through `scripts/site.py`, never a bare
`git push`: it syncs, enforces the folder rules, runs the gate, archives and
pushes. A push to `main` makes GitHub Pages publish.

## The one hard rule

**Edit files under `theme/` only.**

Never touch `content/`, `prompts/`, `archive/`, `scripts/`, `plugins/`, `pelicanconf.py`,
`requirements.txt`, or `.github/`. `site.py publish --theme` reverts everything
outside `theme/` before it validates, so edits elsewhere are silently thrown
away — you will have wasted the run.

The exception is an edit Hamish asks for in chat (a new post, a CV change, a
brief for a future night, something to queue). Those may touch `content/`, `prompts/` and `theme/`,
and go out with `site.py publish --content -m "<what changed>"`. It refuses
anything outside those three folders; the machinery is changed by hand.

## What must keep working

These templates must all continue to exist and render:

| Template | Becomes |
|---|---|
| `base.html` | the shell every page extends |
| `index.html` | `/` — intro (pulled from the `about` page) + post list. The name appears once, in the site header; don't add a second name heading to the intro. The home page header shows the portrait (see below) |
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
- The floating timeline bar at the bottom of the home page is **not part of
  the theme**. `plugins/timeline_bar/` injects it after the theme renders,
  inside a Shadow DOM, so it looks the same every night. Don't restyle,
  replicate or work around it; leave clear space at the bottom of the home
  page (it adds its own bottom padding to `<body>`).
- The words live in `content/` only. `archive/<date>/` keeps each night's
  theme (templates + static), not the built site; every deploy renders
  today's content through every archived theme, so past days show the
  current text in their old design. Templates must therefore render from
  content alone, and keep building with the variables below.
- The home page shows Hamish's portrait, `{{ SITEURL }}/images/portrait.jpg`,
  **circle-cropped, immediately left of the name** in the header. Size and
  frame it to suit the theme, but keep it round and beside the name. The gate
  checks it's there.
- Pelican template variables keep working: `article.content`, `page.content`,
  `article.locale_date`, `articles`, `dates`, `pages`.

## Tonight's brief

`site.py start` prints tonight's plan: the brief, its source, and the
`model`, `budget`, `structure` and any wildcard constraint. Follow all of it.
`budget: small` means stay light; `large` means sketch, build, review.
How briefs are picked and queued: `prompts/README.md`.

When Hamish sends an idea or a link in chat to queue:

- Copy `prompts/queue/_template.md` to the next free `NNN-name.md`.
- For a link, if you can reach it, describe its design in the brief (layout,
  type, palette, spacing, mood) so the night doesn't depend on the site
  staying up. Borrow its spirit; never copy text, logos or exact layouts.
- Publish with `site.py publish --content -m "Queue: <idea>"`.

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
.venv/bin/python scripts/site.py check
```

It checks the site builds, every page still exists, no raw `{{ }}` leaked, no
local asset references are broken, the nav survived, and the timeline still
functions. **A failure means nothing ships and yesterday's theme stays live**,
so iterate until it passes.

Then append one line to `theme/CHANGELOG.md`:
`- DATE — [model you actually ran on · brief source] — one-sentence direction`. Read the last several entries first and
don't repeat a recent direction.

Last, publish: `.venv/bin/python scripts/site.py publish --theme`. Exit 0 means
it is live (or there was nothing to publish); exit 1 means the gate failed and
nothing shipped.
