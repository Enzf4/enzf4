"""Builds assets/header.svg.

Edit the CONTENT block, then run from the repository root:

    pip install fonttools brotli
    python tools/header.py

The name is drawn with custom geometric letterforms defined below. The
other text uses Space Grotesk and DM Mono, subset to the characters in use
and embedded, because GitHub serves README images without external fonts.
The glitch is generated from a fixed seed, so every build is identical.
"""

import base64
import io
import math
import random
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "tools" / "fonts"

# ---- CONTENT ---------------------------------------------------------------

NAME = "ENZO FARIAS"
ROWS = ["FULL STACK", "DEVELOPER"]
TOP = ["ENZF4", "BRAZIL", "LINKEDIN.COM/IN/ENZOFARIASREGO"]
CAPTION = ("01.", "BACKEND, DATA AND INTERFACE, END TO END.")
FOOT_LEFT = ["ENZO FARIAS", "GITHUB.COM/ENZF4"]
FOOT_RIGHT = ["C#/.NET  REACT", "ORACLE  KAFKA"]
SEED = 4

# ---- STYLE -----------------------------------------------------------------

W, H = 880, 600
SPLIT = 318
LIME, INK, PAPER = "#CCFF00", "#0B0B0C", "#EDF4F3"
BLUE, RED = "#2B2BFF", "#FF2B4A"
M = 40  # outer margin

# ---- LETTERFORMS -----------------------------------------------------------
# Units: cap height GH, standard width 6. Each glyph is a list of polygons
# and is clipped to its bounding box with chamfered corners.

GH, S, T = 15.0, 1.9, 1.9  # height, vertical stem, horizontal bar
MID = (GH - T) / 2


def box(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def octagon(x, y, w, h, c):
    return [(x + c, y), (x + w - c, y), (x + w, y + c), (x + w, y + h - c),
            (x + w - c, y + h), (x + c, y + h), (x, y + h - c), (x, y + c)]


GLYPHS = {
    "E": (6, [box(0, 0, S, GH), box(0, 0, 6, T), box(0, MID, 5, T), box(0, GH - T, 6, T)], 1.0),
    "F": (6, [box(0, 0, S, GH), box(0, 0, 6, T), box(0, MID, 5, T)], 1.0),
    "N": (6, [box(0, 0, S, GH), box(6 - S, 0, S, GH),
              [(0, 0), (S + 0.4, 0), (6, GH), (6 - S - 0.4, GH)]], 1.0),
    "Z": (6, [box(0, 0, 6, T), box(0, GH - T, 6, T),
              [(6 - S - 0.4, T - 0.01), (6, T - 0.01), (S + 0.4, GH - T + 0.01), (0, GH - T + 0.01)]], 1.0),
    "O": (6, None, 1.6),
    "A": (6, [box(0, 0, S, GH), box(6 - S, 0, S, GH), box(0, 0, 6, T), box(0, MID + 1, 6, T)], 2.6),
    "R": (6, [box(0, 0, S, GH), box(0, 0, 6, T), box(6 - S, 0, S, MID + T), box(0, MID, 6, T),
              [(2.4, MID + T), (2.4 + S + 0.3, MID + T), (6, GH), (6 - S - 0.3, GH)]], 1.0),
    "I": (S, [box(0, 0, S, GH)], 0.5),
    "S": (6, [box(0, 0, 6, T), box(0, 0, S, MID + T), box(0, MID, 6, T),
              box(6 - S, MID, S, GH - MID), box(0, GH - T, 6, T)], 1.6),
}
TRACK, SPACE = 0.9, 3.2
NAME_GAP = [0.0]


def pts(poly, ox, oy, u):
    return " ".join(f"{ox + x * u:.2f},{oy + y * u:.2f}" for x, y in poly)


def name_glyphs(text, x0, y0, total_width):
    units = sum(SPACE if ch == " " else GLYPHS[ch][0] for ch in text)
    units += TRACK * (len(text) - 1)
    u = total_width / units
    defs, shapes, x = [], [], x0
    for i, ch in enumerate(text):
        if ch == " ":
            NAME_GAP[0] = x + SPACE * u / 2
            x += (SPACE + TRACK) * u
            continue
        gw, polys, c = GLYPHS[ch]
        cid = f"g{i}"
        defs.append(f'<clipPath id="{cid}"><polygon points="{pts(octagon(0, 0, gw, GH, c), x, y0, u)}"/></clipPath>')
        if polys is None:  # O: chamfered ring
            outer = octagon(0, 0, gw, GH, c)
            inner = octagon(S, T, gw - 2 * S, GH - 2 * T, 0.7)
            d = "M" + pts(outer, x, y0, u) + "Z M" + pts(inner, x, y0, u) + "Z"
            shapes.append(f'<path fill-rule="evenodd" d="{d}"/>')
        else:
            body = "".join(f'<polygon points="{pts(p, x, y0, u)}"/>' for p in polys)
            shapes.append(f'<g clip-path="url(#{cid})">{body}</g>')
        x += (gw + TRACK) * u
    return defs, shapes, GH * u


# ---- BUILD -----------------------------------------------------------------


class Doc:
    def __init__(self):
        self.defs, self.body = [], []
        self.chars = {"sg": set(), "mono": set()}

    def add(self, s):
        self.body.append(s)

    def text(self, x, y, s, size, family="mono", fill=INK, anchor="start", extra=""):
        self.chars[family].update(s)
        self.add(f'<text x="{x:g}" y="{y:g}" class="{family}" font-size="{size}" fill="{fill}" '
                 f'text-anchor="{anchor}"{extra}>{escape(s)}</text>')

    def rect(self, x, y, w, h, fill, extra=""):
        self.add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}"{extra}/>')

    def line(self, x1, y1, x2, y2, stroke=INK, sw=1.2):
        self.add(f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke="{stroke}" stroke-width="{sw}"/>')


def crosshair(d, x, y, arm):
    d.line(x - arm, y, x + arm, y, sw=1.4)
    d.line(x, y - arm, x, y + arm, sw=1.4)


def barcode(d, x, y, h, rnd, width):
    cx = x
    while cx < x + width:
        w = rnd.choice([1, 1, 2, 3])
        d.rect(cx, y, w, h, INK)
        cx += w + rnd.choice([1, 2, 2, 3])


def dot_matrix(d, x, y, cols, rows, step):
    for r in range(rows):
        for c in range(cols):
            k = (c / (cols - 1)) * (r / (rows - 1))
            rad = step * 0.46 * k
            if rad > 0.35:
                d.add(f'<circle cx="{x + c * step:g}" cy="{y + r * step:g}" r="{rad:.2f}" fill="{INK}"/>')


def fade(y, top, bot):
    """Dense in the middle of the span, thin at both ends."""
    t = (y - top) / (bot - top)
    return math.sin(math.pi * t) ** 0.6


def corruption(d, rnd, xc, y_top, y_bot, spread):
    """Pixel dissolve around a vertical line, in runs of square cells."""
    cell = 6
    groups = {"a": [], "b": []}
    palette = [(BLUE, 0.46), (INK, 0.22), (RED, 0.14), (PAPER, 0.10), (LIME, 0.08)]
    for y in range(y_top, y_bot, cell):
        x = int(xc - spread * 2.2) // cell * cell
        while x < xc + spread * 2.2:
            p = 0.5 * fade(y, y_top, y_bot) * math.exp(-((x - xc) / spread) ** 2)
            if rnd.random() < p:
                run = rnd.choice([1, 1, 1, 2, 2, 3, 4, 6])
                r = rnd.random()
                for color, weight in palette:
                    r -= weight
                    if r <= 0:
                        break
                g = "b" if rnd.random() < 0.18 else "a"
                groups[g].append(f'<rect x="{x}" y="{y}" width="{run * cell}" height="{cell}" fill="{color}"/>')
                x += run * cell
            else:
                x += cell
    d.add('<g class="px">' + "".join(groups["a"]) + "</g>")
    d.add('<g class="px flicker">' + "".join(groups["b"]) + "</g>")


def grid_patch(d, x, y, w, h, step, color):
    d.rect(x, y, w, h, color)
    lines = []
    for gx in range(1, int(w // step)):
        lines.append(f'<line x1="{x + gx * step}" y1="{y}" x2="{x + gx * step}" y2="{y + h}"/>')
    for gy in range(1, int(h // step)):
        lines.append(f'<line x1="{x}" y1="{y + gy * step}" x2="{x + w}" y2="{y + gy * step}"/>')
    d.add(f'<g stroke="{PAPER}" stroke-width="0.8">{"".join(lines)}</g>')


def build():
    d = Doc()
    rnd = random.Random(SEED)

    # Fields
    d.rect(0, 0, W, SPLIT, LIME)
    d.rect(0, SPLIT, W, H - SPLIT, PAPER)

    # Top label row
    cols = [M, 210, W - M]
    for i, (x, s) in enumerate(zip(cols, TOP)):
        d.text(x, 30, s, 10.5, anchor="end" if i == len(TOP) - 1 else "start")
    d.line(M, 40, W - M, 40, sw=1)
    barcode(d, 300, 18, 14, rnd, 90)

    # Name
    defs, shapes, nh = name_glyphs(NAME, M, 64, W - 2 * M)
    d.defs.extend(defs)
    d.defs.append('<g id="name">' + "".join(shapes) + "</g>")
    ny0, ny1 = 64, 64 + nh
    d.add(f'<use href="#name" fill="{RED}" transform="translate(2.5 0)"/>')
    d.add(f'<use href="#name" fill="{BLUE}" transform="translate(-2.5 0)"/>')
    d.add(f'<use href="#name" fill="{INK}"/>')

    # Displaced slices of the name
    gap = NAME_GAP[0]
    slices = [(gap + 30, W - M + 4, ny0 + nh * 0.27, 12, 9, INK),
              (M - 4, gap - 30, ny0 + nh * 0.80, 5, -12, BLUE)]
    for i, (x0, x1, sy, sh, dx, color) in enumerate(slices):
        d.defs.append(f'<clipPath id="s{i}"><rect x="{x0 - dx:g}" y="{sy:.1f}" width="{x1 - x0:g}" height="{sh}"/></clipPath>')
        d.rect(x0, sy, x1 - x0, sh, LIME)
        d.add(f'<g class="jit j{i}"><use href="#name" fill="{color}" transform="translate({dx} 0)" '
              f'clip-path="url(#s{i})"/></g>')

    # Stencil cut through the name
    d.rect(0, ny0 + nh * 0.64, W, 2.2, LIME)

    # Crosshairs and caption under the name
    cy = ny1 + 34
    crosshair(d, M + 22, cy, 22)
    crosshair(d, W - M - 22, cy, 22)
    d.text(W - M - 64, cy + 4, CAPTION[1], 11, anchor="end")
    d.text(W - M - 64 - len(CAPTION[1]) * 11 * 0.624 - 14, cy + 4, CAPTION[0], 12, family="sg", anchor="end")
    dot_matrix(d, M + 64, SPLIT - 42, 26, 4, 8)

    # Spaced rows on the paper field
    rows_y = [SPLIT + 96, SPLIT + 190]
    for row, y in zip(ROWS, rows_y):
        letters = list(row)
        n = len(letters)
        step = (W - 2 * M - 40) / (n - 1)
        for i, ch in enumerate(letters):
            if ch != " ":
                d.text(M + 20 + i * step, y, ch, 84, family="sg", anchor="middle")
    d.text(-30, rows_y[0], "=", 84, family="sg")
    d.text(W + 30, rows_y[0], ">", 84, family="sg", anchor="end")
    d.text(-34, rows_y[1], "<", 84, family="sg")
    d.text(W + 14, rows_y[1], ":", 84, family="sg", anchor="end")

    # Corruption crossing both fields
    gx = NAME_GAP[0]
    grid_patch(d, gx - 44, 200, 36, 48, 6, BLUE)
    grid_patch(d, gx + 14, 296, 30, 60, 6, BLUE)
    corruption(d, rnd, gx, 96, 520, 34)

    # Footer
    fy = H - 44
    d.line(M, fy - 22, W - M, fy - 22, sw=1)
    d.add(f'<circle cx="{M + 12}" cy="{fy + 4}" r="11" fill="none" stroke="{INK}" stroke-width="3.2" '
          f'stroke-dasharray="54 15" transform="rotate(-40 {M + 12} {fy + 4})"/>')
    d.rect(M + 9, fy + 1, 6, 6, INK)
    for i, s in enumerate(FOOT_LEFT):
        d.text(M + 36, fy + i * 13, s, 10.5)
    cx = W / 2
    d.add(f'<rect x="{cx - 10}" y="{fy - 12}" width="20" height="34" rx="10" fill="none" stroke="{INK}" stroke-width="1.2"/>')
    d.rect(cx - 3, fy - 5, 6, 6, INK)
    d.add(f'<polygon points="{cx - 4},{fy + 14} {cx + 4},{fy + 14} {cx},{fy + 7}" fill="{INK}"/>')
    rx = W - M - 30
    for i, s in enumerate(FOOT_RIGHT):
        d.text(rx - 12, fy + i * 13, s, 10.5, anchor="end")
    d.rect(rx, fy - 10, 15, 26, RED)
    d.rect(rx + 15, fy - 10, 15, 26, BLUE)

    return d


# ---- OUTPUT ----------------------------------------------------------------


def font_face(file, family, chars):
    font = TTFont(FONTS / file)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern"]
    sub = subset.Subsetter(opts)
    sub.populate(text="".join(sorted(chars)))
    sub.subset(font)
    font.flavor = "woff2"
    buf = io.BytesIO()
    font.save(buf)
    data = base64.b64encode(buf.getvalue()).decode()
    return f"@font-face{{font-family:'{family}';src:url(data:font/woff2;base64,{data}) format('woff2');}}"


CSS_MOTION = """
.jit{animation:jit 5.2s steps(1) infinite}
.j1{animation-delay:-1.3s}.j2{animation-delay:-2.9s}.j3{animation-delay:-4.1s}
@keyframes jit{0%,86%,100%{transform:translateX(0)}88%{transform:translateX(-18px)}
90%{transform:translateX(11px)}92%{transform:translateX(-5px)}}
.flicker{animation:flk 3.7s steps(1) infinite}
@keyframes flk{0%,60%,100%{opacity:1}62%{opacity:0}66%{opacity:1}68%{opacity:0}70%{opacity:1}}
@media (prefers-reduced-motion:reduce){.jit,.flicker{animation:none}}
"""


def render(d):
    css = (
        font_face("SpaceGrotesk-Medium.woff2", "SG", d.chars["sg"])
        + font_face("DMMono-Medium.woff2", "DMM", d.chars["mono"])
        + ".sg{font-family:'SG',sans-serif;font-weight:500;letter-spacing:-0.02em}"
        + ".mono{font-family:'DMM',ui-monospace,monospace;font-weight:500;letter-spacing:0.04em;white-space:pre}"
        + CSS_MOTION.replace("\n", "")
    )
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
