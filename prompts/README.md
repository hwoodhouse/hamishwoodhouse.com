# Design briefs

Each night the retheme agent looks for a brief in this order:

1. A `prompt_override` typed into a manual workflow run (Actions → Nightly
   retheme → Run workflow).
2. `YYYY-MM-DD.md` matching tonight's UTC date.
3. `_master.md`, the standing fallback.

Dated files are plain prose, any length. Write them whenever inspiration
strikes — days, weeks, months ahead. Delete them after they've run or leave
them; a past date is simply never picked again.

The agent is forbidden from editing anything in this directory.
