import os

AUTHOR = "Hamish Woodhouse"
SITENAME = "Hamish Woodhouse"
SITEDESCRIPTION = "Personal site. The theme is redesigned by an AI agent every night."

# Overridden by scripts/snapshot.py, which builds each archived day with
# SITEURL=/archive/<date> so links and assets resolve inside the snapshot
# directory instead of pointing back at the live site.
SITEURL = os.environ.get("SITEURL", "")
RELATIVE_URLS = False

PATH = "content"
PAGE_PATHS = ["pages"]
ARTICLE_PATHS = ["posts"]
OUTPUT_PATH = "output"

TIMEZONE = "Europe/London"
DEFAULT_LANG = "en"
# %-d is glibc-only and breaks local builds on Windows; keep it portable.
DEFAULT_DATE_FORMAT = "%d %B %Y"

THEME = "theme"

# Injects the floating theme-timeline bar into the home page after the theme
# renders. It lives outside theme/ so the nightly retheme can't touch it.
PLUGIN_PATHS = ["plugins"]
PLUGINS = ["timeline_bar"]

ARTICLE_URL = "posts/{slug}/"
ARTICLE_SAVE_AS = "posts/{slug}/index.html"
PAGE_URL = "{slug}/"
PAGE_SAVE_AS = "{slug}/index.html"

# "archives" backs the Posts listing; "timeline" is the archive slider.
DIRECT_TEMPLATES = ["index", "archives", "timeline"]
ARCHIVES_SAVE_AS = "posts/index.html"
TIMELINE_SAVE_AS = "timeline/index.html"

# Taxonomy pages aren't used — a personal site this small doesn't need them,
# and every extra template is one more thing a redesign can break.
CATEGORY_SAVE_AS = ""
TAG_SAVE_AS = ""
AUTHOR_SAVE_AS = ""
CATEGORIES_SAVE_AS = ""
TAGS_SAVE_AS = ""
AUTHORS_SAVE_AS = ""
DEFAULT_CATEGORY = "posts"
USE_FOLDER_AS_CATEGORY = False

FEED_ALL_ATOM = "feed.xml"
CATEGORY_FEED_ATOM = None
TRANSLATION_FEED_ATOM = None
AUTHOR_FEED_ATOM = None
AUTHOR_FEED_RSS = None

DEFAULT_PAGINATION = False
SUMMARY_MAX_LENGTH = 50
