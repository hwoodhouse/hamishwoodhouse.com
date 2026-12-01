# Design briefs

## What runs tonight (first match wins)

1. **One-off from chat**: `site.py start --brief "..."`.
2. **Dated**: `prompts/YYYY-MM-DD.md` for tonight's UTC date.
3. **Queue**: the first ready file in `prompts/queue/` (sorted by name).
   - Skipped on `open_days` (default Sunday).
4. **Open night**: `_master.md`. The agent designs from its own taste, plus a random wildcard constraint.

Check what's queued: `python scripts/site.py queue`. The next 14 nights: `python scripts/site.py schedule`.

## In Memos (easiest)

- **Add a brief:** write a memo tagged `#site-brief`. It's imported at the start of the next nightly run.
  ```
  #site-brief
  Risograph zine
  budget: small
  model: rotate
  Two inks, misregistered on purpose. https://example.com: love the texture.
  ```
  - First line: title. Optional `key: value` lines: `date`, `model`, `budget`, `structure`, `not_before`.
  - `date: YYYY-MM-DD` pins it to that night; otherwise it joins the end of the queue.
- **Look ahead:** the pinned `#site-schedule` memo lists the next 14 nights, rewritten every night.
- **History:** one `#site-night` memo per night, with the brief, model, changelog line and a link to that day's design.
- **After import:** a brief gets `#site-queued`. Later edits to that memo aren't picked up; post a new one instead.

## Adding to the queue

- **Write it yourself**: copy `queue/_template.md` to `queue/NNN-name.md`. The lowest number runs first. GitHub's web editor works fine.
- **Send inspiration**: a link plus what you like about it. Either:
  - write it into a queue file, or
  - tell Hermes or Claude in chat, and they'll write the file.
- **Pin to a date**: name the file `YYYY-MM-DD.md` (in `prompts/`), or set `not_before:` on a queued one.

## Settings (front matter, all optional)

| Key | Values | Meaning |
|---|---|---|
| `model` | `default` · `rotate` · model id | `rotate` picks from `models` by date |
| `budget` | `small` · `medium` · `large` | CSS tweak → full rebuild with sketch and review |
| `max_tokens` | number | hard cap, if the runner supports one |
| `structure` | `free` · `keep` · a sentence | how far templates may change |
| `not_before` | `YYYY-MM-DD` | queue item waits until then |

- Defaults: front matter in `_master.md`.
- Open nights use `open_model` (default `rotate`) and `open_budget` (default `large`).

## After a night

- **Success**: the queue item moves to `prompts/done/DATE-name.md`.
- **Gate failure**: it stays at the head of the queue and is retried the next night.
- The changelog line records the model and brief source, so models can be compared on `/timeline/`.
