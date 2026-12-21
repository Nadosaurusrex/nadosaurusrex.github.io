#!/usr/bin/env python3
"""
lastmod.py - the day each page of the site last changed, for sitemap.xml.

Writes _data/lastmod.yml, one line per page:  "source file": YYYY-MM-DD.  sitemap.xml
reads that file and gives each address its <lastmod>.  Nothing else on the site reads it.
Standard library only (Python 3.8+).  Needs git and the repository's full history.

  python3 tools/lastmod.py            rewrite _data/lastmod.yml
  python3 tools/lastmod.py --check    change nothing; fail if the file is out of date
  python3 tools/lastmod.py --list     print each page, its date and the commit it comes from

.github/workflows/sitemap-dates.yml runs the second form on every pull request and fails
it when the file is out of date; the first form, run on that branch, brings it up to date.
The publish script (tools/sync.py) does not run this tool.  After a publish the file is
therefore one step behind until the next pull request: a new essay is not in it yet, and
sitemap.xml gives it its publication date meanwhile; the home page and Writing, which
now list that essay, keep their earlier day.  The day is then too early, never too late.

Which day
  The day the change reached the main branch: GitHub Pages rebuilds the site on every
  push to main, so that is the day the page as served changed.  For a pull request it is
  the day of the merge, not of the commits in it.  Days are UTC days, because a search
  engine reads a date without a time as midnight UTC, and so never as later than the change.
  A change that is not on main yet has no such day: it gets the day of its commit (today,
  if it is not committed), and the next run after the merge puts the day of the merge in
  its place if the two differ.

What counts as a change of a page
  - its own source file (text or front matter);
  - for a page that lists the essays (the home page and Writing, through
    _includes/essay-list.html): a change in that list in the page's language, which is an
    essay added or removed, or a new title, subtitle, date, language or address of one.
    A change in the body of an essay changes that essay only;
  - for a page that lists the talks (the home page and Speaking, through
    _includes/talk-list.html): a change in _data/talks.yml.
What does not count
  Files that every page shares: _layouts/, the other _includes/, _config.yml,
  _data/i18n.yml, assets/.  A change there (a word in the footer, a new stylesheet) would
  give every page the same new date without the page's own text having changed, and
  search engines stop trusting dates that move like that.  The links to the previous and
  next essay and the link to the other language come from the layouts and do not count.

Limits
  - Front matter is read one line per key, with no YAML library: a title written over
    several lines is not seen to change.
  - The home page shows the newest five essays; a new title of an older one still counts
    as a change of the home page.
  - "Main's own line" is the chain of first parents.  GitHub's merge buttons keep it, and
    so does tools/sync.py, which rebases.  A merge of main made by hand into a local main
    and pushed would make the pages it brought in count on the day of that merge.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import functools
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = "_config.yml"
OUT = "_data/lastmod.yml"
MAIN = ("origin/main", "main")                 # the branch GitHub Pages builds, as known here
ESSAY_DIRS = ("_posts", "_translations")       # the collections of _config.yml
PAGE_EXTENSIONS = (".html", ".htm", ".md", ".markdown")
TALKS = "_data/talks.yml"
# An include that lists other things -> what it lists.
LISTS = {"essay-list.html": "essays", "essays-in.html": "essays", "talk-list.html": "talks"}
# What decides how an essay shows in a list (_includes/essay-list.html) and where it is.
ESSAY_LIST_KEYS = ("title", "subtitle", "date", "lang", "slug", "permalink")

HEADER = """\
# The day each page last changed, for sitemap.xml: "source file": YYYY-MM-DD.
# Written by tools/lastmod.py from the repository's history. Do not edit: run
#   python3 tools/lastmod.py
# That file says which day is meant and what counts as a change. A check on every pull
# request fails if this file is out of date. A page that is not listed here yet: see sitemap.xml.
"""

OUT_OF_DATE = """\
lastmod: %s is out of date:
%s
What to do: on this branch, run
    python3 tools/lastmod.py
and commit %s.  Nothing else needs to change.
This can be needed even when this branch changed none of the pages named above: an essay
published since the tool last ran, or an earlier pull request merged on a later day than
its commits, leaves the stored day behind until the tool runs again."""

FM_RE = re.compile(r"\A---[ \t]*\r?\n(.*?\r?\n)?---[ \t]*(\r?\n|\Z)", re.S)
INCLUDE_RE = re.compile(r"{%-?\s*include\s+([\w./-]+)")


class Problem(Exception):
    pass


# ----------------------------------------------------------------------------- git and files

def git(*args, ok=(0,)) -> str:
    p = subprocess.run(["git", "-C", ROOT] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode not in ok:
        raise Problem("git %s failed:\n%s" % (" ".join(args), p.stderr.decode("utf-8", "replace").strip()))
    return p.stdout.decode("utf-8", "replace")


@functools.lru_cache(maxsize=None)
def read(commit, path):
    """The file's bytes at a commit, or in the working tree when commit is None; None if absent."""
    if commit is None:
        try:
            with open(os.path.join(ROOT, path), "rb") as f:
                return f.read()
        except OSError:
            return None
    p = subprocess.run(["git", "-C", ROOT, "cat-file", "blob", "%s:%s" % (commit, path)],
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return p.stdout if p.returncode == 0 else None


@functools.lru_cache(maxsize=None)
def files(commit, folder=""):
    """Paths under a folder at a commit, or in the working tree (tracked or new, not ignored)."""
    spec = [folder] if folder else []
    if commit is None:
        out = git("ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *spec)
        return tuple(sorted(p for p in set(out.split("\0")) if p and os.path.isfile(os.path.join(ROOT, p))))
    out = git("ls-tree", "-r", "-z", "--name-only", commit, "--", *spec)
    return tuple(sorted(p for p in out.split("\0") if p))


def front_matter(data) -> dict:
    """Top-level 'key: value' scalars of a file's front matter (no YAML library); {} if none."""
    if not data:
        return {}
    m = FM_RE.match(data.decode("utf-8", "replace"))
    if not m:
        return {}
    fm = {}
    for line in (m.group(1) or "").splitlines():
        k = re.match(r"([A-Za-z_][\w-]*):[ \t]*(.*?)[ \t]*$", line)
        if k:
            fm[k.group(1)] = k.group(2).strip("\"'")
    return fm


def has_front_matter(data) -> bool:
    return bool(data) and FM_RE.match(data.decode("utf-8", "replace")) is not None


@functools.lru_cache(maxsize=None)
def config_text() -> str:
    return (read(None, CONFIG) or b"").decode("utf-8", "replace")


def config_value(key: str, default: str = "") -> str:
    m = re.search(r"^%s:[ \t]*(.*?)[ \t]*$" % re.escape(key), config_text(), re.M)
    return m.group(1).strip("\"'") if m and m.group(1) else default


def config_list(key: str) -> list:
    m = re.search(r"^%s:[ \t]*\n((?:[ \t]+-.*\n?|[ \t]*#.*\n?|[ \t]*\n)*)" % re.escape(key), config_text(), re.M)
    return [i.strip().strip("\"'") for i in re.findall(r"^[ \t]+-[ \t]*(.+?)[ \t]*$", m.group(1), re.M)] if m else []


# ----------------------------------------------------------------------------- days

def today() -> str:
    return _dt.datetime.now(_dt.timezone.utc).date().isoformat()


@functools.lru_cache(maxsize=None)
def day(commit: str) -> str:
    """The UTC day a commit was made (its committer date)."""
    stamp = int(git("show", "-s", "--format=%ct", commit).strip())
    return _dt.datetime.fromtimestamp(stamp, _dt.timezone.utc).date().isoformat()


# ----------------------------------------------------------------------------- history

@functools.lru_cache(maxsize=None)
def first_parent(commit: str):
    out = git("rev-parse", "-q", "--verify", commit + "^1", ok=(0, 1)).strip()
    return out or None


def main_line(base):
    """
    The newest commit of the main branch's own line (its first parents) that HEAD contains.
    On main that is HEAD; on a branch it is where the branch last took main in, whether by
    starting from it or by merging it.  Days before it are read along main's line, where
    a merged pull request counts on the day of its merge.
    """
    head = git("rev-parse", "HEAD").strip()
    if base is None:
        for ref in MAIN:
            if git("rev-parse", "-q", "--verify", ref + "^{commit}", ok=(0, 1)).strip():
                base = ref
                break
        else:
            return head
    contained = set(git("rev-list", head).split())
    for commit in git("rev-list", "--first-parent", base).split():
        if commit in contained:
            return commit
    return head


def arrived(view, paths, anchor):
    """
    When did what `view` shows become what it is now?  Returns (day, commit); the commit
    is "" when the change is not committed yet.  Returns None when no commit ever touched
    what the view reads (a list of talks with no talks file).  `view` maps a commit (None:
    the working tree) to a value; `paths` are the files it reads, to skip commits that
    touch none of them.
    """
    now = view(None)
    if view("HEAD") != now:
        return today(), ""
    on_main = view(anchor) == now
    # As on main: read main's own line.  Changed on this branch: read the branch.
    walk = [anchor] if on_main else ["HEAD", "^" + anchor]
    found = None
    for commit in git("rev-list", "--first-parent", *walk, "--", *paths).split():
        found = commit
        parent = first_parent(commit)
        if parent is None or view(parent) != now:
            break
    if found is None:
        if on_main:
            return None
        # Differs from main, yet no commit of the branch touches it: a merge of main that
        # kept the branch's side.  The branch's newest commit stands for it until the merge.
        found = git("rev-parse", "HEAD").strip()
    return day(found), found


# ----------------------------------------------------------------------------- what a page shows

def file_view(path):
    return lambda commit: read(commit, path)


def essays_view(lang: str):
    """The essays a reader of one language is shown, as _includes/essays-in.html picks them."""
    site_lang = config_value("lang", "en")

    @functools.lru_cache(maxsize=None)
    def view(commit):
        essays = []
        for folder in ESSAY_DIRS:
            for path in files(commit, folder):
                fm = front_matter(read(commit, path))
                if fm.get("published") == "false":
                    continue
                fm.setdefault("lang", site_lang)
                essays.append((path, fm))
        shown = []
        for path, fm in essays:
            ref = fm.get("ref")
            if fm["lang"] == lang or not ref or not any(
                    o.get("ref") == ref and o["lang"] == lang for _, o in essays):
                shown.append((path,) + tuple(fm.get(k, "") for k in ESSAY_LIST_KEYS))
        return tuple(sorted(shown))
    return view


def lists_in(path: str) -> set:
    """What the page lists: the includes named in LISTS, in the page or in its layouts."""
    found, seen = set(), set()
    while path and path not in seen:
        seen.add(path)
        data = read(None, path)
        if data is None:
            break
        found.update(LISTS[i] for i in INCLUDE_RE.findall(data.decode("utf-8", "replace")) if i in LISTS)
        layout = front_matter(data).get("layout", "")
        path = "_layouts/%s.html" % layout if layout and layout not in ("null", "none", "~") else None
    return found


def views_of(path: str) -> list:
    """Everything whose change is a change of this page, as (view, files it reads)."""
    views = [(file_view(path), [path])]
    lists = lists_in(path)
    if "essays" in lists:
        lang = front_matter(read(None, path)).get("lang") or config_value("lang", "en")
        views.append((essays_view(lang), list(ESSAY_DIRS)))
    if "talks" in lists:
        views.append((file_view(TALKS), [TALKS]))
    return views


def pages() -> list:
    """The source files of the pages sitemap.xml lists: essays, and pages with front matter."""
    excluded = [e.rstrip("/") for e in config_list("exclude")]
    found = []
    for path in files(None):
        if not path.lower().endswith(PAGE_EXTENSIONS):
            continue
        top = path.split("/")[0]
        if top not in ESSAY_DIRS:
            if top.startswith(("_", ".")) or path == "404.html":
                continue
            if any(path == e or path.startswith(e + "/") for e in excluded):
                continue
        data = read(None, path)
        fm = front_matter(data)
        if not has_front_matter(data) or fm.get("sitemap") == "false" or fm.get("published") == "false":
            continue
        found.append(path)
    return found


def compute(base=None) -> dict:
    """{source file: (day, commit or None)} for every page."""
    if git("rev-parse", "--is-shallow-repository").strip() == "true":
        raise Problem("this clone does not have the full history (it is shallow), and the dates "
                      "come from the history.  Run:  git fetch --unshallow")
    anchor = main_line(base)
    dates = {}
    for path in pages():
        changes = [arrived(view, paths, anchor) for view, paths in views_of(path)]
        dates[path] = max((c for c in changes if c), key=lambda c: c[0])
    return dates


# ----------------------------------------------------------------------------- the data file

def render(dates: dict) -> str:
    # An empty line between the pages: two changes that each move another page's day then
    # merge without a conflict, which git would report for lines that touch.
    return HEADER + "".join('\n"%s": %s\n' % (path, dates[path][0]) for path in sorted(dates))


def stored() -> dict:
    data = read(None, OUT)
    text = data.decode("utf-8", "replace") if data else ""
    return dict(re.findall(r'^"(.+)":[ \t]*(\d{4}-\d{2}-\d{2})[ \t]*$', text, re.M))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="The day each page last changed, for sitemap.xml.")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="change nothing; fail if %s is out of date" % OUT)
    mode.add_argument("--list", action="store_true", help="print each page, its date and the commit it comes from")
    ap.add_argument("--base", default=None, help="the main branch as known here (default: origin/main, else main)")
    args = ap.parse_args(argv)
    try:
        dates = compute(args.base)
    except Problem as e:
        print("lastmod: %s" % e, file=sys.stderr)
        return 2
    if args.list:
        for path in sorted(dates):
            d, commit = dates[path]
            print("%s  %-10s  %s" % (d, commit[:7] if commit else "(not committed)", path))
        return 0
    if args.check:
        have = stored()
        wrong = ["  %s: %s says %s, the history says %s%s" % (
                     path, OUT, have.get(path, "nothing"), dates[path][0],
                     " (commit %s)" % dates[path][1][:7] if dates[path][1] else "")
                 for path in sorted(dates) if have.get(path) != dates[path][0]]
        wrong += ["  %s: listed in %s, but it is not a page of the site (any more)" % (path, OUT)
                  for path in sorted(set(have) - set(dates))]
        if wrong or (read(None, OUT) or b"").decode("utf-8", "replace") != render(dates):
            print(OUT_OF_DATE % (OUT, "\n".join(wrong) or "  (its layout differs from what the tool writes)",
                                 OUT), file=sys.stderr)
            return 1
        print("lastmod: %s is up to date (%d pages)" % (OUT, len(dates)))
        return 0
    text = render(dates)
    if (read(None, OUT) or b"").decode("utf-8", "replace") == text:
        print("lastmod: %s is up to date (%d pages)" % (OUT, len(dates)))
        return 0
    os.makedirs(os.path.dirname(os.path.join(ROOT, OUT)), exist_ok=True)
    with open(os.path.join(ROOT, OUT), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("lastmod: wrote %s (%d pages)" % (OUT, len(dates)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
