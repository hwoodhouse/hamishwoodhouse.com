---
# Copy this file to prompts/queue/NNN-short-name.md (lowest number runs first).
# Every key is optional; delete any you don't need and the _master.md default applies.
title: One line describing the idea
model: default            # default | rotate | a model id, e.g. claude-opus-5-5
budget: medium            # small = mostly CSS | medium | large = sketch, build, review
max_tokens:               # optional hard cap, if the runner supports one
structure: free           # free | keep | or a sentence, e.g. "two columns, nav on the left"
not_before:               # optional YYYY-MM-DD; waits in the queue until then
---

What you want, in plain words. Any length.

Inspiration (optional): a link, plus what you like about it:
- https://example.com — the calm type and the wide margins.

Describe what to borrow (mood, type, palette, rhythm). The nightly agent takes
inspiration from it; it never copies a site's text, logo or exact layout.
