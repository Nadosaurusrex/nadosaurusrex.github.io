#!/usr/bin/env python3
"""
Tests for lastmod.py.  Each one builds a small site in a temporary git repository, with
commits on chosen days, and runs the tool there.  Standard library only:

  python3 tools/test_lastmod.py
"""
import datetime
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

TOOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lastmod.py")
TODAY = lambda: datetime.datetime.now(datetime.timezone.utc).date().isoformat()

SITE = {
    "_config.yml": "title: Test\nlang: en\ntimezone: Europe/London\nexclude:\n  - tools/\n  - posts/\n  - README.md\n",
    "_layouts/default.html": "<html>{{ content }}</html>\n",
    "_layouts/home.html": "---\nlayout: default\n---\n{% include essay-list.html lang=lang %}\n{% include talk-list.html %}\n",
    "_includes/essay-list.html": "{%- include essays-in.html -%}\n",
    "_data/talks.yml": "- title: A talk\n",
    "index.html": "---\nlayout: home\nref: home\n---\nHello\n",
    "it/index.html": "---\nlayout: home\nlang: it\nref: home\n---\nCiao\n",
    "writing.html": "---\nlayout: default\n---\n{% include essay-list.html lang=page.lang %}\n",
    "speaking.md": "---\nlayout: default\n---\n{% include talk-list.html %}\n",
    "about.md": "---\nlayout: default\n---\nAbout\n",
    "it/writing.html": "---\nlayout: default\nlang: it\n---\n{% include essay-list.html lang=page.lang %}\n",
    "404.html": "---\nlayout: default\n---\nNot found\n",
    "unpublished.md": "---\npublished: false\n---\nNot yet\n",
    "feed.xml": "---\nlayout: null\n---\n",
    "hidden.html": "---\nsitemap: false\n---\n",
    "plain.html": "no front matter\n",
    "README.md": "---\n---\nnot a page\n",
    "posts/draft.md": "---\ntitle: source\n---\n",
    "_posts/2026-01-01-one.md": "---\ntitle: One\nlang: en\nref: one\n---\nBody\n",
}
PAGES = ["_posts/2026-01-01-one.md", "about.md", "index.html", "it/index.html", "it/writing.html",
         "speaking.md", "writing.html"]


class Repo:
    def __init__(self):
        self.dir = tempfile.mkdtemp(prefix="lastmod-test-")
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test.invalid")
        self.git("config", "commit.gpgsign", "false")
        os.makedirs(os.path.join(self.dir, "tools"))
        shutil.copy(TOOL, os.path.join(self.dir, "tools", "lastmod.py"))
        for path, text in SITE.items():
            self.write(path, text)

    def git(self, *args, when=None):
        env = dict(os.environ)
        if when:
            env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = when
        return subprocess.run(["git", "-C", self.dir] + list(args), env=env, check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.decode()

    def write(self, path, text):
        full = os.path.join(self.dir, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(text)

    def commit(self, when, message="change"):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message, when=when)

    def merge(self, branch, when):
        self.git("merge", "-q", "--no-ff", "-m", "Merge " + branch, branch, when=when)

    def tool(self, *args):
        return subprocess.run([sys.executable, os.path.join(self.dir, "tools", "lastmod.py")] + list(args),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def dates(self):
        p = self.tool("--list")
        assert p.returncode == 0, p.stderr.decode()
        return {line.split()[-1]: line.split()[0] for line in p.stdout.decode().splitlines()}


class LastmodTest(unittest.TestCase):
    def setUp(self):
        self.r = Repo()
        self.addCleanup(shutil.rmtree, self.r.dir, True)
        self.r.commit("2026-03-01T12:00:00+00:00", "site")

    def test_which_files_are_pages(self):
        self.assertEqual(sorted(self.r.dates()), PAGES)

    def test_the_day_is_a_utc_day(self):
        self.r.write("about.md", "---\nlayout: default\n---\nAbout, again\n")
        self.r.commit("2026-07-02T00:30:00+01:00")          # 2 July in London, still 1 July in UTC
        d = self.r.dates()
        self.assertEqual(d["about.md"], "2026-07-01")
        self.assertEqual(d["index.html"], "2026-03-01")

    def test_a_merged_branch_counts_on_the_day_of_the_merge(self):
        self.r.git("checkout", "-q", "-b", "work")
        self.r.write("about.md", "---\nlayout: default\n---\nAbout, again\n")
        self.r.commit("2026-03-05T12:00:00+00:00")
        self.assertEqual(self.r.dates()["about.md"], "2026-03-05")      # on the branch: its commit
        self.r.git("checkout", "-q", "main")
        self.r.merge("work", "2026-03-08T12:00:00+00:00")
        self.assertEqual(self.r.dates()["about.md"], "2026-03-08")      # on main: the merge
        self.assertEqual(self.r.dates()["index.html"], "2026-03-01")

    def test_a_branch_that_merged_main_keeps_mains_days(self):
        self.r.git("checkout", "-q", "-b", "work")
        self.r.write("about.md", "---\nlayout: default\n---\nAbout, again\n")
        self.r.commit("2026-03-05T12:00:00+00:00")
        self.r.git("checkout", "-q", "main")
        self.r.write("speaking.md", "---\nlayout: default\n---\nNew {% include talk-list.html %}\n")
        self.r.commit("2026-03-06T12:00:00+00:00")
        self.r.git("checkout", "-q", "work")
        self.r.merge("main", "2026-03-09T12:00:00+00:00")
        d = self.r.dates()
        self.assertEqual(d["speaking.md"], "2026-03-06")    # changed on main, not by this branch
        self.assertEqual(d["about.md"], "2026-03-05")

    def test_a_change_not_committed_yet_is_today(self):
        self.r.write("about.md", "---\nlayout: default\n---\nAbout, again\n")
        self.r.write("new.md", "---\nlayout: default\n---\nNew page\n")
        d = self.r.dates()
        self.assertEqual((d["about.md"], d["new.md"]), (TODAY(), TODAY()))
        self.assertEqual(d["index.html"], "2026-03-01")

    def test_an_essays_body_changes_that_essay_only(self):
        self.r.write("_posts/2026-01-01-one.md", "---\ntitle: One\nlang: en\nref: one\n---\nBody, corrected\n")
        self.r.commit("2026-03-05T12:00:00+00:00")
        d = self.r.dates()
        self.assertEqual(d["_posts/2026-01-01-one.md"], "2026-03-05")
        self.assertEqual({d[p] for p in PAGES[1:]}, {"2026-03-01"})

    def test_a_new_title_changes_the_pages_that_list_essays(self):
        self.r.write("_posts/2026-01-01-one.md", "---\ntitle: One, renamed\nlang: en\nref: one\n---\nBody\n")
        self.r.commit("2026-03-05T12:00:00+00:00")
        d = self.r.dates()
        for page in ("index.html", "it/index.html", "writing.html", "it/writing.html", "_posts/2026-01-01-one.md"):
            self.assertEqual(d[page], "2026-03-05", page)
        self.assertEqual((d["about.md"], d["speaking.md"]), ("2026-03-01", "2026-03-01"))

    def test_a_translation_changes_the_lists_of_its_language_only(self):
        # The Italian lists showed the English essay; now they show its Italian version.
        self.r.write("_translations/uno.md", "---\ntitle: Uno\nlang: it\nref: one\ntranslation: true\n---\nTesto\n")
        self.r.commit("2026-03-05T12:00:00+00:00")
        d = self.r.dates()
        self.assertEqual((d["it/index.html"], d["it/writing.html"]), ("2026-03-05", "2026-03-05"))
        self.assertEqual(d["_translations/uno.md"], "2026-03-05")
        self.assertEqual((d["index.html"], d["writing.html"]), ("2026-03-01", "2026-03-01"))

    def test_talks_change_the_pages_that_list_talks(self):
        self.r.write("_data/talks.yml", "- title: A talk\n- title: Another\n")
        self.r.commit("2026-03-05T12:00:00+00:00")
        d = self.r.dates()
        for page in ("index.html", "it/index.html", "speaking.md"):
            self.assertEqual(d[page], "2026-03-05", page)
        self.assertEqual((d["about.md"], d["writing.html"]), ("2026-03-01", "2026-03-01"))

    def test_shared_files_change_no_page(self):
        self.r.write("_layouts/default.html", "<html>{{ content }}<footer></footer></html>\n")
        self.r.write("_config.yml", SITE["_config.yml"] + "description: new\n")
        self.r.commit("2026-03-05T12:00:00+00:00")
        self.assertEqual(set(self.r.dates().values()), {"2026-03-01"})

    def test_a_change_undone_is_not_a_change(self):
        self.r.write("about.md", "---\nlayout: default\n---\nAbout, again\n")
        self.r.commit("2026-03-05T12:00:00+00:00")
        self.r.write("about.md", SITE["about.md"])
        self.r.commit("2026-03-06T12:00:00+00:00")
        self.assertEqual(self.r.dates()["about.md"], "2026-03-06")      # the text of 1 March came back on the 6th

    def test_check(self):
        self.assertEqual(self.r.tool("--check").returncode, 1)         # no data file yet
        self.assertEqual(self.r.tool().returncode, 0)
        self.r.commit("2026-03-02T12:00:00+00:00", "dates")
        self.assertEqual(self.r.tool("--check").returncode, 0)
        self.r.write("about.md", "---\nlayout: default\n---\nAbout, again\n")
        self.r.commit("2026-03-05T12:00:00+00:00")
        p = self.r.tool("--check")                                      # page changed, date did not
        self.assertEqual(p.returncode, 1)
        self.assertIn("about.md: _data/lastmod.yml says 2026-03-01, the history says 2026-03-05", p.stderr.decode())
        self.assertEqual(self.r.tool().returncode, 0)
        self.r.commit("2026-03-05T12:05:00+00:00", "dates")
        self.assertEqual(self.r.tool("--check").returncode, 0)

    def test_check_after_a_merge_on_a_later_day(self):
        self.r.git("checkout", "-q", "-b", "work")
        self.r.write("about.md", "---\nlayout: default\n---\nAbout, again\n")
        self.r.commit("2026-03-05T12:00:00+00:00")
        self.r.tool()
        self.r.commit("2026-03-05T12:05:00+00:00", "dates")
        self.assertEqual(self.r.tool("--check").returncode, 0)         # on the branch: the day of its commit
        self.r.git("checkout", "-q", "main")
        self.r.merge("work", "2026-03-08T12:00:00+00:00")
        p = self.r.tool("--check")
        self.assertEqual(p.returncode, 1)
        self.assertIn("about.md: _data/lastmod.yml says 2026-03-05, the history says 2026-03-08", p.stderr.decode())

    def test_check_after_an_essay_published_without_the_tool(self):
        self.r.tool()
        self.r.commit("2026-03-02T12:00:00+00:00", "dates")
        self.r.write("_posts/2026-03-10-two.md", "---\ntitle: Two\nlang: en\nref: two\n---\nBody\n")
        self.r.commit("2026-03-10T12:00:00+00:00", "Sync")              # as the publish script does: no tool
        self.r.git("checkout", "-q", "-b", "work")
        self.r.write("about.md", "---\nlayout: default\n---\nAbout, again\n")
        self.r.commit("2026-03-12T12:00:00+00:00")
        p = self.r.tool("--check")                                      # the next pull request carries it
        self.assertEqual(p.returncode, 1)
        said = p.stderr.decode()
        self.assertIn("_posts/2026-03-10-two.md: _data/lastmod.yml says nothing, the history says 2026-03-10", said)
        self.assertIn("index.html: _data/lastmod.yml says 2026-03-01, the history says 2026-03-10", said)
        self.assertIn("writing.html: _data/lastmod.yml says 2026-03-01, the history says 2026-03-10", said)
        self.assertIn("about.md: _data/lastmod.yml says 2026-03-01, the history says 2026-03-12", said)
        self.assertIn("What to do: on this branch, run\n    python3 tools/lastmod.py\n", said)
        self.assertIn("even when this branch changed none of the pages named above", said)
        self.assertEqual(self.r.tool().returncode, 0)
        self.r.commit("2026-03-12T12:05:00+00:00", "dates")
        self.assertEqual(self.r.tool("--check").returncode, 0)

    def test_a_squashed_pull_request_counts_on_the_day_it_landed(self):
        self.r.git("checkout", "-q", "-b", "work")
        self.r.write("about.md", "---\nlayout: default\n---\nAbout, again\n")
        self.r.commit("2026-03-05T12:00:00+00:00")
        self.r.git("checkout", "-q", "main")
        self.r.git("merge", "-q", "--squash", "work")
        self.r.commit("2026-03-08T12:00:00+00:00", "Squashed")
        self.assertEqual(self.r.dates()["about.md"], "2026-03-08")

    def test_a_merge_of_main_that_keeps_the_branchs_side(self):
        self.r.git("checkout", "-q", "-b", "work")
        self.r.write("speaking.md", "---\nlayout: default\n---\nNew {% include talk-list.html %}\n")
        self.r.commit("2026-03-05T12:00:00+00:00")
        self.r.git("checkout", "-q", "main")
        self.r.write("about.md", "---\nlayout: default\n---\nAbout, again\n")
        self.r.commit("2026-03-06T12:00:00+00:00")
        self.r.git("checkout", "-q", "work")
        self.r.git("merge", "-q", "-s", "ours", "-m", "Merge main, keep ours", "main", when="2026-03-09T12:00:00+00:00")
        d = self.r.dates()                                  # about.md differs from main, by the merge alone
        self.assertEqual((d["about.md"], d["speaking.md"]), ("2026-03-09", "2026-03-05"))

    def test_two_changes_on_the_same_day_one_not_committed(self):
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        self.r.write("speaking.md", "---\nlayout: default\n---\nNew {% include talk-list.html %}\n")
        self.r.commit(now)
        self.r.write("_data/talks.yml", "- title: A talk\n- title: Another\n")
        d = self.r.dates()
        self.assertEqual((d["speaking.md"], d["index.html"]), (TODAY(), TODAY()))

    def test_a_list_with_nothing_to_list(self):
        self.r.git("rm", "-q", "_data/talks.yml")
        self.r.commit("2026-03-05T12:00:00+00:00")
        self.assertEqual(self.r.dates()["speaking.md"], "2026-03-05")   # the talks went that day
        r = Repo()
        self.addCleanup(shutil.rmtree, r.dir, True)
        os.remove(os.path.join(r.dir, "_data", "talks.yml"))            # here there never were any
        r.commit("2026-03-01T12:00:00+00:00", "site")
        self.assertEqual(r.dates()["speaking.md"], "2026-03-01")

    def test_a_page_removed_fails_the_check_until_the_file_is_rewritten(self):
        self.r.tool()
        self.r.commit("2026-03-02T12:00:00+00:00", "dates")
        self.r.git("rm", "-q", "about.md")
        self.r.commit("2026-03-05T12:00:00+00:00")
        p = self.r.tool("--check")
        self.assertEqual(p.returncode, 1)
        self.assertIn("about.md: listed in _data/lastmod.yml, but it is not a page", p.stderr.decode())
        self.r.tool()
        self.assertEqual(self.r.tool("--check").returncode, 0)

    def test_two_branches_that_move_neighbouring_days_merge_without_conflict(self):
        self.r.tool()
        self.r.commit("2026-03-02T12:00:00+00:00", "dates")
        for branch, page in (("a", "about.md"), ("b", "index.html")):       # neighbours in the data file
            self.r.git("checkout", "-q", "-b", branch, "main")
            self.r.write(page, SITE[page] + "More\n")
            self.r.commit("2026-03-05T12:00:00+00:00")
            self.r.tool()
            self.r.commit("2026-03-05T12:05:00+00:00", "dates")
        self.r.git("checkout", "-q", "main")
        self.r.merge("a", "2026-03-05T13:00:00+00:00")
        self.r.merge("b", "2026-03-05T14:00:00+00:00")                      # raises on a conflict
        self.assertEqual(self.r.tool("--check").returncode, 0)

    def test_a_shallow_clone_is_refused(self):
        clone = tempfile.mkdtemp(prefix="lastmod-test-")
        self.addCleanup(shutil.rmtree, clone, True)
        subprocess.run(["git", "clone", "-q", "--depth", "1", "file://" + self.r.dir, clone], check=True)
        p = subprocess.run([sys.executable, os.path.join(clone, "tools", "lastmod.py"), "--list"],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(p.returncode, 2)
        self.assertIn("full history", p.stderr.decode())


if __name__ == "__main__":
    unittest.main()
