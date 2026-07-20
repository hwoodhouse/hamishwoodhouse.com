Title: A site that redesigns itself every night
Date: 2026-07-20 09:00
Slug: hello-world
Summary: The words here stay put. Everything around them is rewritten by an agent while I sleep.

The words on this page will stay where I put them. Everything around them —
the layout, the type, the colour, the motion — is rewritten every night by an
agent that has never seen tomorrow's version either.

The mechanics are deliberately boring. Content is markdown, built by Pelican.
The theme is a single directory of templates and CSS. A scheduled job wakes up
after midnight, reads a design brief for that date, rewrites the theme, checks
the site still builds and still makes sense, and commits. If any part of that
fails, nothing is committed and yesterday's design simply stays up.

Every version is kept. The [timeline](/timeline/) lets you drag back through
previous days and see the site as it looked then, assets and all.

I'm curious which constraints turn out to matter. Legibility and contrast are
enforced. Beyond that the brief is mostly an invitation to try something.
