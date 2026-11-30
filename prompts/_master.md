---
# Defaults for every night. A queued or dated brief overrides any of these.
model: default            # default = whatever the runner uses; rotate = pick from models
models: claude-opus-5-5, claude-sonnet-5-5, claude-fable-5-2   # names must match what the runner accepts
budget: medium            # small | medium | large
max_tokens:               # optional hard cap, if the runner supports one
structure: free           # free | keep | or a sentence of instructions
open_days: Sun            # always an open night, even if the queue has items

# Settings for open nights only (no queued or dated brief):
open_model: rotate
open_budget: large
---

# Open night

No brief from Hamish tonight. This one is yours: make the site look the way
*you* think it should look today.

Start from your own taste, not a checklist. Some ways in, if you want them:
today's date (season, weather, notable days, anniversaries), a material or
object you find beautiful, a print or screen tradition, a single word you build
everything from. An idea nobody would expect is better than a safe one.

Sketch two or three directions in a sentence each, pick the one you'd be
proudest of, then commit to it fully. Change the structure, the type and the
rhythm of the page, not just the palette.

Hold on to two things: it must stay legible, and it must stay usable. Bold is
the point; illegible is a failure.

Check `theme/CHANGELOG.md` and don't repeat anything from the last week.

## Wildcards

- Use one typeface only, in as many ways as you can.
- No colour: black, white and one grey.
- Everything aligns to a visible grid.
- No rounded corners, shadows or gradients anywhere.
- The home page must fit in one screen at desktop width.
- Design it as if it were printed, then make it work on screen.
- Use a colour palette taken from a single photograph you describe in the changelog.
- No wildcard tonight; full freedom.
