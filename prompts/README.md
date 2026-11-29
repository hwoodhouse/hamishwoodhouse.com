# Design briefs

Each night the retheme agent looks for a brief in this order:

1. A one-off brief given to Hermes in chat for an ad-hoc run
   (`site.py start --brief "..."`).
2. `YYYY-MM-DD.md` matching tonight's UTC date.
3. `_master.md`, the standing fallback.

Dated files are plain prose, any length. Write them whenever inspiration
strikes — days, weeks, months ahead. Delete them after they've run or leave
them; a past date is simply never picked again.

The nightly run never edits this directory. Hermes adds a brief here only
when asked to in chat.
