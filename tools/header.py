"""Builds assets/header.svg.

Edit the CONTENT block, then run from the repository root:

    pip install fonttools brotli
    python tools/header.py

Fonts are subset to the characters in use and embedded, because GitHub
serves README images without access to external fonts. Archivo is stored as
a static instance of the variable font (wdth 125, wght 800). Every random
element comes from a fixed seed, so builds are identical.
"""

import base64
import io
import random
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "tools" / "fonts"

# ---- CONTENT ---------------------------------------------------------------

HANDLE = "ENZF4"
REGION = "BR"
STACK = [("C#/.NET", "purple"), ("REACT", "lime"), ("ORACLE", "green"), ("KAFKA", "blue")]
TABS = ["PROFILE", "STACK", "CONTACT"]
NAME = "ENZO FARIAS"
ROLE = "FULL STACK DEVELOPER  |  BRAZIL"
REVIEW = "STACK REVIEW [START]"
SOURCE = ["SOURCE ID ENZF4", "GROUP FULL-STACK"]
CORNER = "PROFILE [ACTIVE]"
KEYS = [("G", "github.com/Enzf4"), ("L", "linkedin.com/in/enzofariasrego")]
SEED = 7

# ---- STYLE -----------------------------------------------------------------

W, H = 880, 480
BAR_TOP, BAR_BOT = 56, 428
C = {
    "bg": "#0D100F", "bar": "#111315", "line": "#26292C",
    "text": "#ECEDEA", "muted": "#8A8F93", "ink": "#0B0C0C",
    "lime": "#C8F22A", "teal": "#2FC7A6", "chip": "#D8D9D6", "bronze": "#B48C6C",
    "purple": "#A774FF", "green": "#33D68E", "blue": "#4F8CFF", "tab": "#2A2D30",
}

FACES = {
    "serif": ("InstrumentSerif-Regular.woff2", 0.0),
    "wide": ("Archivo-ExpandedExtraBold.woff2", 0.0),
    "mono": ("DMMono-Regular.woff2", 0.02),
    "monob": ("DMMono-Medium.woff2", 0.04),
}

# ---- TEXT METRICS ----------------------------------------------------------

_fonts = {}


def font(family):
    if family not in _fonts:
        _fonts[family] = TTFont(FONTS / FACES[family][0])
    return _fonts[family]


def width(s, family, size):
    f = font(family)
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    adv = sum(hmtx[cmap.get(ord(ch), cmap[ord(" ")])][0] for ch in s)
    return adv / upm * size + FACES[family][1] * size * len(s)


# ---- DOCUMENT --------------------------------------------------------------


class Doc:
    def __init__(self):
        self.defs, self.body = [], []
        self.chars = {k: set() for k in FACES}

    def add(self, s):
        self.body.append(s)

    def text(self, x, y, s, size, family="mono", fill="text", anchor="start", extra=""):
        self.chars[family].update(s)
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" class="{family}" font-size="{size}" '
                 f'fill="{C.get(fill, fill)}" text-anchor="{anchor}"{extra}>{escape(s)}</text>')

    def rect(self, x, y, w, h, fill, rx=0, extra=""):
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
                 f'fill="{C.get(fill, fill)}"{extra}/>')

    def frame(self, x, y, w, h, stroke, rx=0, sw=1):
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
                 f'fill="none" stroke="{C.get(stroke, stroke)}" stroke-width="{sw}"/>')

    def line(self, x1, y1, x2, y2, stroke="line", sw=1):
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                 f'stroke="{C.get(stroke, stroke)}" stroke-width="{sw}"/>')


# ---- PIECES ----------------------------------------------------------------


def icon(d, kind, x, y, color):
    """12 px glyphs drawn from rectangles, top-left at (x, y)."""
    c = C[color]
    if kind == "purple":
        d.frame(x + 1, y + 1, 10, 10, c, sw=1.6)
        d.rect(x + 4, y + 4, 4, 4, c)
    elif kind == "green":
        for i in range(3):
            d.rect(x, y + 1 + i * 4, 12, 2.4, c)
    elif kind == "blue":
        d.add(f'<path d="M{x + 6} {y} L{x + 12} {y + 3.5} V{y + 8.5} L{x + 6} {y + 12} L{x} {y + 8.5} '
              f'V{y + 3.5} Z" fill="none" stroke="{c}" stroke-width="1.6"/>')
        d.rect(x + 4.5, y + 4.5, 3, 3, c)
    elif kind == "lime":
        d.rect(x, y + 4.5, 12, 3, c)
        d.rect(x + 4.5, y, 3, 12, c)


def ring(d, cx, cy, r, color, sw=2.4):
    d.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{C.get(color, color)}" '
          f'stroke-width="{sw}" stroke-dasharray="{r * 4.6:.1f} {r * 1.6:.1f}" '
          f'transform="rotate(-60 {cx} {cy})"/>')


def keycap(d, x, y, label, size=10):
    w = max(14, width(label, "monob", size) + 8)
    d.frame(x, y, w, 14, "muted", rx=2, sw=1)
    d.text(x + w / 2, y + 10.5, label, size, "monob", "muted", anchor="middle")
    return w


def crosshair(d, x, y, arm, color="lime", sw=1):
    d.line(x - arm, y, x + arm, y, color, sw)
    d.line(x, y - arm, x, y + arm, color, sw)


def top_bar(d):
    x, y = 28, 18
    w = 26 + width(HANDLE, "wide", 11) + 12
    d.rect(x, y, w, 24, "chip", rx=12)
    ring(d, x + 14, y + 12, 6, "ink", 2.2)
    d.text(x + 26, y + 16.5, HANDLE, 11, "wide", "ink")
    x += w - 2
    d.rect(x, y, 46, 24, "bronze", rx=12)
    d.add(f'<rect x="{x - 2}" y="{y}" width="14" height="24" fill="{C["bronze"]}"/>')
    d.line(x + 8, y + 12, x + 18, y + 12, "ink", 1.2)
    d.rect(x + 11, y + 10, 4, 4, "ink")
    d.text(x + 30, y + 16.5, REGION, 10, "monob", "ink", anchor="middle")
    x += 46 + 18
    for label, kind in STACK:
        icon(d, kind, x, y + 6, kind)
        d.text(x + 18, y + 16, label, 11, "monob")
        x += 18 + width(label, "monob", 11) + 18

    # Tabs, right aligned
    widths = [width(t, "wide", 9.5) + 22 for t in TABS]
    x = W - 28 - 16 - 8 - sum(widths) - 6 * (len(TABS) - 1)
    x -= 16 + 8
    keycap(d, x, y + 5, "Q")
    x += 22
    for i, (t, w) in enumerate(zip(TABS, widths)):
        d.rect(x, y + 1, w, 22, "chip" if i == 0 else "tab", rx=3)
        d.text(x + w / 2, y + 16, t, 9.5, "wide", "ink" if i == 0 else "muted", anchor="middle")
        x += w + 6
    keycap(d, x + 2, y + 5, "E")


def mosaic(d, rnd, x0, x1, y0, y1, cell, side):
    """Wall of teal screen tiles that fades toward the centre."""
    tiles, flick = [], []
    for y in range(y0, y1, cell):
        for x in range(x0, x1, cell):
            t = (x - x0) / (x1 - x0)
            edge = (1 - t) if side == "left" else t
            if rnd.random() > 0.08 + 0.8 * edge ** 1.4:
                continue
            a = rnd.choice([0.06, 0.1, 0.14, 0.2, 0.3, 0.45]) * (0.2 + 0.8 * edge)
            s = cell - 2
            tile = f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{C["teal"]}" opacity="{a:.2f}"/>'
            (flick if rnd.random() < 0.06 else tiles).append(tile)
    d.add("<g>" + "".join(tiles) + "</g>")
    d.add('<g class="flick">' + "".join(flick) + "</g>")


def scene(d, rnd):
    top, bot = BAR_TOP, BAR_BOT
    d.defs.append(
        '<radialGradient id="glow" cx="50%" cy="48%" r="60%">'
        f'<stop offset="0" stop-color="{C["teal"]}" stop-opacity="0.22"/>'
        f'<stop offset="1" stop-color="{C["teal"]}" stop-opacity="0"/></radialGradient>'
        '<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse">'
        '<rect width="4" height="1" fill="#000" opacity="0.35"/></pattern>'
    )
    d.rect(0, top, W, bot - top, "url(#glow)")
    mosaic(d, rnd, 0, 272, top + 6, bot - 6, 16, "left")
    mosaic(d, rnd, 608, W, top + 6, bot - 6, 16, "right")
    d.rect(0, top, W, bot - top, "url(#scan)")

    # Corner reticles with labels
    for cx, cy, anchor in [(20, top + 18, "start"), (W - 20, top + 18, "end"),
                           (20, bot - 16, "start"), (W - 20, bot - 16, "end")]:
        crosshair(d, cx, cy, 9)
        tx = cx + 16 if anchor == "start" else cx - 16
        d.text(tx, cy + 3, CORNER, 8.5, "mono", "lime", anchor=anchor)



def banner(d):
    bx, bw = 128, W - 256
    by, top_h, bot_h = 178, 70, 30
    bh = top_h + bot_h

    # Side rails with square markers
    for yy in (by, by + bh):
        d.line(bx - 52, yy, bx - 8, yy, "lime", 1)
        d.line(bx + bw + 8, yy, bx + bw + 52, yy, "lime", 1)
        d.rect(bx - 12, yy - 4, 8, 8, "lime")
        d.rect(bx + bw + 4, yy - 4, 8, 8, "lime")
    for xx in (bx - 52, bx + bw + 52):
        d.line(xx, by - 18, xx, by + 18, "lime", 1)
        d.line(xx, by + bh - 18, xx, by + bh + 18, "lime", 1)

    d.rect(bx, by, bw, bh, "lime")
    d.line(bx, by + top_h, bx + bw, by + top_h, "ink", 1)
    for cx, cy in [(bx + 6, by + 6), (bx + bw - 14, by + 6), (bx + 6, by + bh - 14), (bx + bw - 14, by + bh - 14)]:
        d.frame(cx, cy, 8, 8, "ink", sw=1)

    # Name with crosshair flanks
    size = 46
    nw = width(NAME, "serif", size)
    mid = W / 2
    d.text(mid, by + 51, NAME, size, "serif", "ink", anchor="middle")
    for sgn in (-1, 1):
        x_in = mid + sgn * (nw / 2 + 16)
        x_out = mid + sgn * (nw / 2 + 74)
        d.line(x_in, by + 35, x_out, by + 35, "ink", 1)
        crosshair(d, x_in + sgn * 20, by + 35, 10, "ink", 1)

    d.text(mid, by + top_h + 20, ROLE, 12.5, "wide", "ink", anchor="middle")

    # Above the banner
    d.rect(bx, by - 30, 8, 3, "lime")
    d.rect(bx + 10, by - 30, 3, 3, "lime")
    d.rect(bx + 15, by - 30, 12, 3, "lime")
    d.text(bx, by - 14, "SYS SCAN [YES]", 8.5, "mono", "lime")

    # Below the banner: stack review line
    y = by + bh + 24
    d.text(bx, y, REVIEW, 8.5, "mono", "lime")
    x = bx
    for label, _ in STACK:
        seg = f"{label} . . . . . . OK"
        d.text(x, y + 14, seg, 8.5, "mono", "lime", extra=' opacity="0.75"')
        x += width(seg, "mono", 8.5) + 22

    # Source block, right
    for i, s in enumerate(SOURCE):
        d.text(bx + bw, by - 26 + i * 12, s, 8.5, "mono", "muted", anchor="end")


def bottom_bar(d):
    y = BAR_BOT
    d.rect(0, y, W, H - y, "bar")
    d.line(0, y, W, y, "line", 1)
    x, ty = 28, y + 26
    for key, label in KEYS:
        w = keycap(d, x, ty - 11, key)
        d.text(x + w + 8, ty, label, 11, "mono")
        x += w + 8 + width(label, "mono", 11) + 26

    # Round controls, right
    x = W - 28
    for kind in ("help", "gear", "mail"):
        x -= 26
        d.rect(x, ty - 14, 26, 20, "tab", rx=4)
        if kind == "help":
            d.text(x + 13, ty, "?", 11, "monob", "muted", anchor="middle")
        elif kind == "gear":
            ring(d, x + 13, ty - 4, 5, "muted", 2)
        else:
            d.frame(x + 7, ty - 9, 12, 9, "muted", sw=1.2)
        x -= 6
    x -= 12
    for i in range(3):
        cx = x - 14 - i * 30
        if i == 1:
            d.add(f'<circle cx="{cx}" cy="{ty - 4}" r="13" fill="#1C1F22" stroke="{C["lime"]}" stroke-width="1.4"/>')
            ring(d, cx, ty - 4, 6, "lime", 2.6)
        else:
            d.add(f'<circle cx="{cx}" cy="{ty - 4}" r="11" fill="{C["tab"]}"/>')
            crosshair(d, cx, ty - 4, 4, "muted", 1.2)


def build():
    d = Doc()
    rnd = random.Random(SEED)
    d.rect(0, 0, W, H, "bg")
    scene(d, rnd)
    d.rect(0, 0, W, BAR_TOP, "bg", extra=' opacity="0.85"')
    d.line(0, BAR_TOP, W, BAR_TOP, "line", 1)
    top_bar(d)
    banner(d)
    bottom_bar(d)
    return d


# ---- OUTPUT ----------------------------------------------------------------


def font_face(family, chars):
    f = TTFont(FONTS / FACES[family][0])
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern"]
    sub = subset.Subsetter(opts)
    sub.populate(text="".join(sorted(chars)) or " ")
    sub.subset(f)
    f.flavor = "woff2"
    buf = io.BytesIO()
    f.save(buf)
    data = base64.b64encode(buf.getvalue()).decode()
    return f"@font-face{{font-family:'{family}';src:url(data:font/woff2;base64,{data}) format('woff2');}}"


def render(d):
    css = "".join(font_face(fam, ch) for fam, ch in d.chars.items() if ch)
    for fam, (_, track) in FACES.items():
        css += f".{fam}{{font-family:'{fam}';letter-spacing:{track}em;white-space:pre}}"
    css += (".flick{animation:flk 4.3s steps(1) infinite}"
            "@keyframes flk{0%,55%,100%{opacity:1}57%{opacity:0.2}61%{opacity:1}63%{opacity:0}66%{opacity:1}}"
            "@media (prefers-reduced-motion:reduce){.flick{animation:none}}")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="Enzo Farias, full stack developer">\n'
        f"<style>{css}</style>\n<defs>{''.join(d.defs)}</defs>\n"
        + "\n".join(d.body)
        + "\n</svg>\n"
    )


def main():
    out = ROOT / "assets" / "header.svg"
    out.write_text(render(build()), encoding="utf-8")
    print(f"{out.relative_to(ROOT)}  {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
