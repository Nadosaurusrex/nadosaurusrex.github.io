# Blog

A plain Jekyll site published by GitHub Pages (built by GitHub on every push; no local tooling needed).

- Posts live in _posts/ (generated).  Write new ones as Markdown files in posts/ and run
  python3 tools/sync.py --push
- Look & feel: _layouts/ and assets/css/site.css (no theme gem, no build step).
- Settings: _config.yml (title, description, author).
- Two languages: every page and essay is in English (at the root) and Italian (under /it/),
  joined by a shared `ref`; the words of each language are in _data/i18n.yml. See posts/README.md.
- sitemap.xml gives each page the day it last changed. The days are in _data/lastmod.yml,
  which tools/lastmod.py writes from the git history (that file says what counts as a change).
  tools/sync.py runs it on every publish. After changing a page any other way, run
  python3 tools/lastmod.py  and commit the result; a check on every pull request
  (.github/workflows/sitemap-dates.yml) fails if that was forgotten. If a merge ever
  conflicts in _data/lastmod.yml, run the tool again: it rewrites the whole file.
- SETUP_LOG.md (kept locally, git-ignored) records what the automated setup did and decided.
