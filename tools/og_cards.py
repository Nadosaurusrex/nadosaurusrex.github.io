#!/usr/bin/env python3
"""
og_cards.py - make the share image (og:image / twitter:image) of every post.

Each post and each translation gets assets/img/og/<slug>.png, 1200x630, in the
look of the original card: the ladder illustration (tools/og/background.png, the old
card with its text removed), the title in Source Serif 4, nadirmohamed.com in Inter.
When two versions of an essay share a slug (the Italian version of "Access, not talent."
keeps the address /it/p/laccesso-non-il-talento/), the second one's image gets its
language added: <slug>-it.png.
assets/img/og/card.png is the default for every other page: "Access", the writing
tagline, and nadirmohamed.com. assets/img/og/card-it.png is the same card with the
Italian tagline from _data/i18n.yml, for the Italian pages under it/.

The script also rewrites the block between "# og-cards:start" and "# og-cards:end"
in _config.yml, so each post's page points to its own image.

Usage (from the blog folder):
  pip3 install pillow numpy        # once
  python3 tools/og_cards.py        # after adding or renaming a post, then publish as usual

The two fonts (SIL Open Font License) are downloaded once from the Google Fonts
repository into ~/.cache/og-cards/.
"""
from __future__ import annotations

import os
import re
import sys
import urllib.request

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("og_cards.py needs Pillow and numpy:  pip3 install pillow numpy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKGROUND = os.path.join(ROOT, "tools", "og", "background.png")
OUT_DIR = os.path.join(ROOT, "assets", "img", "og")
CONFIG = os.path.join(ROOT, "_config.yml")
SITE_ADDRESS = "nadirmohamed.com"

FONT_CACHE = os.path.expanduser("~/.cache/og-cards")
FONTS = {
    "serif": ("SourceSerif4.ttf",
              "https://raw.githubusercontent.com/google/fonts/main/ofl/sourceserif4/SourceSerif4%5Bopsz%2Cwght%5D.ttf"),
    "sans": ("Inter.ttf",
             "https://raw.githubusercontent.com/google/fonts/main/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf"),
}

# Measured on the original card (1200x630).
CREAM = (241, 234, 218)          # title
AMBER = (240, 218, 170)          # address
LEFT = 184                       # left edge of the text
MAX_RIGHT = 840                  # keep clear of the ladder and the two figures
TITLE_SIZE = 112                 # "Access, not talent." at this size matches the original
LINE_GAP = 1.116                 # baseline to baseline, in ems (125 px at 112)
TITLE_MIDDLE = 237               # vertical middle of the original two-line title
ADDRESS_BASELINE = 570
ADDRESS_SIZE = 17
ADDRESS_TRACKING = 1.25


def font_file(kind: str) -> str:
    name, url = FONTS[kind]
    path = os.path.join(FONT_CACHE, name)
    if not os.path.exists(path):
        os.makedirs(FONT_CACHE, exist_ok=True)
        print("downloading %s" % name)
        urllib.request.urlretrieve(url, path)
    return path


def font(kind: str, size: float, weight: int, opsz: float) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(font_file(kind), size)
    values = []
    for axis in f.get_variation_axes():
        n = axis["name"].decode() if isinstance(axis["name"], bytes) else str(axis["name"])
        n = n.lower()
        if n.startswith("weight"):
            values.append(weight)
        elif n.startswith("optical"):
            values.append(max(axis["minimum"], min(axis["maximum"], opsz)))
        else:
            values.append(axis.get("default", axis["minimum"]))
    f.set_variation_by_axes(values)
    return f


def serif(size: float) -> ImageFont.FreeTypeFont:
    return font("serif", size, 650, 60)


def typographic(text: str) -> str:
    return text.replace("'", "\u2019")


def candidate_lines(title: str, n: int) -> list:
    """Every way to break the title into n lines at spaces; a break after a comma is kept."""
    words = title.split()
    if n == 1:
        return [[title]]
    out = []

    def rec(start, left, acc):
        if left == 1:
            out.append(acc + [" ".join(words[start:])])
            return
        for i in range(start + 1, len(words) - left + 2):
            rec(i, left - 1, acc + [" ".join(words[start:i])])

    if len(words) >= n:
        rec(0, n, [])
    comma = [c for c in out if any(line.endswith(",") for line in c[:-1])]
    return comma or out


def layout_title(title: str):
    """Largest size (up to the original's) and fewest lines that fit; lines as even as possible."""
    title = typographic(title)
    width = MAX_RIGHT - LEFT
    for n, smallest in ((1, TITLE_SIZE), (2, 92), (3, 72)):
        for size in range(TITLE_SIZE, smallest - 1, -2):
            f = serif(size)
            best = None
            for lines in candidate_lines(title, n):
                widths = [f.getlength(line) for line in lines]
                if max(widths) <= width:
                    score = max(widths) - min(widths)
                    if best is None or score < best[0]:
                        best = (score, lines)
            if best:
                return f, size, best[1]
    raise SystemExit("title too long for the card: %r" % title)


def palette_of(img: Image.Image):
    used = sorted({c for _, c in img.getcolors(256)})
    pal = np.array(img.getpalette()[:768]).reshape(-1, 3)
    return np.array(used, dtype=np.uint8), pal[used].astype(int)


def to_palette(rgb: np.ndarray, background: Image.Image) -> Image.Image:
    """Map onto the original card's 64 colours, which gives the printed edge of its letters."""
    idx_list, colours = palette_of(background)
    flat = rgb.reshape(-1, 3).astype(int)
    out = np.empty(len(flat), dtype=np.uint8)
    for s in range(0, len(flat), 60000):
        chunk = flat[s:s + 60000]
        d = ((chunk[:, None, :] - colours[None, :, :]) ** 2).sum(2)
        out[s:s + 60000] = idx_list[d.argmin(1)]
    img = Image.fromarray(out.reshape(rgb.shape[:2]), "P")
    img.putpalette(background.getpalette())
    return img


def draw_card(lines_spec, path: str) -> None:
    """lines_spec: list of (text, font, baseline_y, colour, tracking)."""
    background = Image.open(BACKGROUND)
    base = np.array(background.convert("RGB")).astype(float)
    grain = base - base[60:512, 8:166].reshape(-1, 3).mean(0)      # the paper texture
    rgb = base.copy()
    for text, f, baseline, colour, tracking in lines_spec:
        mask = Image.new("L", (base.shape[1], base.shape[0]), 0)
        d = ImageDraw.Draw(mask)
        if tracking:
            x = LEFT
            for ch in text:
                d.text((x, baseline), ch, font=f, fill=255, anchor="ls")
                x += f.getlength(ch) + tracking
        else:
            d.text((LEFT, baseline), text, font=f, fill=255, anchor="ls")
        a = (np.array(mask).astype(float) / 255.0)[:, :, None]
        ink = np.array(colour, dtype=float)[None, None, :] + grain
        rgb = rgb * (1 - a) + ink * a
    img = to_palette(np.clip(rgb, 0, 255).round(), background)
    img.save(path, optimize=True)


def address_spec():
    f = font("sans", ADDRESS_SIZE, 400, 14)
    return (SITE_ADDRESS, f, ADDRESS_BASELINE, AMBER, ADDRESS_TRACKING)


def title_card(title: str, path: str) -> None:
    f, size, lines = layout_title(title)
    gap = round(LINE_GAP * size)
    cap = f.getbbox("H", anchor="ls")[1]                       # negative: cap height above baseline
    block = -cap + gap * (len(lines) - 1)                       # cap top of line 1 to last baseline
    first = round(TITLE_MIDDLE - block / 2 - cap)
    spec = [(line, f, first + i * gap, CREAM, 0) for i, line in enumerate(lines)]
    draw_card(spec + [address_spec()], path)


def default_card(name: str, tagline: str, path: str) -> None:
    big = serif(150)
    small = font("serif", 44, 500, 36)
    # The tagline goes on two lines, after its first sentence, to stay clear of the ladder;
    # a sentence too wide for that space (the Italian one) is split again, as evenly as it goes.
    parts = re.split(r"(?<=[.!?])\s+", tagline, maxsplit=1) if tagline else []
    lines = []
    for part in parts:
        for n in range(1, len(part.split()) + 1):
            fits = [c for c in candidate_lines(part, n) if max(small.getlength(x) for x in c) <= MAX_RIGHT - LEFT]
            if fits:
                lines += min(fits, key=lambda c: max(small.getlength(x) for x in c))
                break
    spec = [(name, big, 250, CREAM, 0)]
    spec += [(line, small, 330 + i * 54, CREAM, 0) for i, line in enumerate(lines)]
    draw_card(spec + [address_spec()], path)


# ----------------------------------------------------------------------------- site

def front_matter(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        m = re.match(r"---\s*\n(.*?)\n---", fh.read(), re.S)
    fm = {}
    for line in (m.group(1) if m else "").splitlines():
        k = re.match(r"([A-Za-z_]+):\s*(.*)$", line)
        if k:
            v = k.group(2).strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            fm[k.group(1)] = v
    return fm


def pages():
    """(source path relative to the site, title, slug) for every post and translation."""
    out = []
    taken = set()
    for folder in ("_posts", "_translations"):
        d = os.path.join(ROOT, folder)
        for name in sorted(os.listdir(d)):
            if not name.endswith((".md", ".markdown", ".html")):
                continue
            fm = front_matter(os.path.join(d, name))
            stem = os.path.splitext(name)[0]
            if folder == "_posts":
                stem = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", stem)
            slug = fm.get("slug") or stem
            if fm.get("permalink"):
                slug = fm["permalink"].strip("/").split("/")[-1]
            if slug in taken:
                slug = "%s-%s" % (slug, fm.get("lang") or "en")
            taken.add(slug)
            out.append(("%s/%s" % (folder, name), fm.get("title") or stem, slug))
    return out


def italian_tagline() -> str:
    """writing_tagline under it: in _data/i18n.yml (read with a pattern: no YAML module needed)."""
    with open(os.path.join(ROOT, "_data", "i18n.yml"), encoding="utf-8") as fh:
        text = fh.read()
    part = text.split("\nit:", 1)[1] if "\nit:" in text else ""
    m = re.search(r'^  writing_tagline:\s*"(.*?)"\s*$', part, re.M)
    return m.group(1) if m else ""


def config_value(key: str) -> str:
    with open(CONFIG, encoding="utf-8") as fh:
        m = re.search(r"^%s:\s*\"?(.*?)\"?\s*$" % re.escape(key), fh.read(), re.M)
    return m.group(1) if m else ""


def write_config(entries) -> None:
    with open(CONFIG, encoding="utf-8") as fh:
        text = fh.read()
    block = ["  # og-cards:start  (written by tools/og_cards.py: each post's share image)"]
    for src, image in entries:
        block.append('  - scope: {path: "%s"}' % src)
        block.append("    values: {image: %s}" % image)
    block.append("  # og-cards:end")
    new = re.sub(r"  # og-cards:start.*?  # og-cards:end", "\n".join(block), text, flags=re.S)
    if new == text and "# og-cards:start" not in text:
        raise SystemExit("_config.yml has no '# og-cards:start' ... '# og-cards:end' block under defaults:")
    with open(CONFIG, "w", encoding="utf-8") as fh:
        fh.write(new)


def main() -> int:
    os.makedirs(OUT_DIR, exist_ok=True)
    entries = []
    for src, title, slug in pages():
        rel = "/assets/img/og/%s.png" % slug
        title_card(title, os.path.join(ROOT, rel.lstrip("/")))
        entries.append((src, rel))
        print("  %s  <- %s" % (rel, title))
    name = config_value("writing_title") or "Access"
    tagline = config_value("writing_tagline")
    default_card(name, typographic(tagline), os.path.join(OUT_DIR, "card.png"))
    print("  /assets/img/og/card.png  <- default (%s)" % name)
    tagline_it = italian_tagline()
    if tagline_it:
        default_card(name, typographic(tagline_it), os.path.join(OUT_DIR, "card-it.png"))
        print("  /assets/img/og/card-it.png  <- Italian default (%s)" % name)
    write_config(entries)
    print("_config.yml: %d post images set" % len(entries))
    return 0


if __name__ == "__main__":
    sys.exit(main())
