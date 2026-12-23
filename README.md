# nadirmohamed.com

This repository holds the source of [nadirmohamed.com](https://nadirmohamed.com), the personal site of Nadir Mohamed. The site has a short bio, the essays of Access and a list of talks, in English and Italian. The views on it are Nadir Mohamed's own.

The site was at nadosaurusrex.github.io until December 2026, and that address now redirects to nadirmohamed.com. It is a plain Jekyll site that GitHub Pages builds on every push to the main branch; no local tooling is needed to build it.

- Posts live in _posts/ (generated).  Write new ones as Markdown files in posts/ and run
  python3 tools/sync.py --push
- Look & feel: _layouts/ and assets/css/site.css (no theme gem, no build step).
- Settings: _config.yml (title, description, author).
- Two languages: every page and essay is in English (at the root) and Italian (under /it/),
  joined by a shared `ref`; the words of each language are in _data/i18n.yml. See posts/README.md.
- sitemap.xml gives each page the day it last changed. The days are in _data/lastmod.yml,
  which tools/lastmod.py writes from the git history (that file says what counts as a change).
  On a branch that changes a page, run  python3 tools/lastmod.py  and commit the result; a
  check on every pull request (.github/workflows/sitemap-dates.yml) fails if the file is out
  of date. Publishing (tools/sync.py) does not run the tool: until the next pull request, a
  new essay is listed with its publication date, and any other page that is not in the file
  yet is listed without a date. If a merge ever conflicts in _data/lastmod.yml, run the tool
  again: it rewrites the whole file.
- SETUP_LOG.md (kept locally, git-ignored) records what the automated setup did and decided.
