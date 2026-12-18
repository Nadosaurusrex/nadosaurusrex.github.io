# Writing a new post

1. Create a file in this folder, e.g.  my-new-essay.md
2. First line:  # The title of the post      (then a blank line, then your text in Markdown)
3. Publish:     python3 tools/sync.py --push   (from the blog folder, in Terminal)

Optional front matter instead of the '# Title' line:

    ---
    title: "The title"
    subtitle: "One line under the title"
    date: 2026-09-01
    ---

Images: put them in assets/img/<anything>/ and reference them as
![description]({{ site.baseurl }}/assets/img/<anything>/picture.jpg)

Unfinished pieces can live in ../drafts/ until you move them here: that folder is ignored by git,
so drafts stay on this Mac and are never uploaded (remember the repository itself is public).
Editing a file here and re-running the sync updates the post; its date and address stay the same.

## Two languages

Every essay is on the site in English and in Italian. Write it in either language, as above,
and add two lines to its front matter: its language and a short name that joins it to its
translation (the slug is a good choice):

    lang: it
    ref: my-new-essay

The translation is a file in _translations/ (not here), with the same `ref`, the other
language, `translation: true`, and its own address: /en/p/<slug>/ for an English version,
/it/p/<slug>/ for an Italian one. Copy one of the files already there.
Then run  python3 tools/og_cards.py  so the new versions get their share images.

The two versions link to each other from the top right of the page, and search engines are
told they are the same essay. If an essay has no translation yet, it still appears, but
only in its own language's list, and the link at the top right goes to the other language's home page.
