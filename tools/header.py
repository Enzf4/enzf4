"""Builds assets/header-light.svg and assets/header-dark.svg.

Edit the CONTENT block, then run from the repository root:

    pip install fonttools brotli
    python tools/header.py

The fonts are subset to the characters in use and embedded, because
GitHub serves README images without access to external fonts.
"""

import base64
import io
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "tools" / "fonts"

# ---- CONTENT ---------------------------------------------------------------

HANDLE = "Enzf4"
LOCATION = "BRAZIL"
NAME = "Enzo Farias"
ROLE = "Full Stack Developer"
SUMMARY = ["Backend, database and", "frontend, end to end."]

STACK_TITLE = ("STACK", ["Full stack"])
STACK = [
    ("BACKEND", "C#/.NET"),
    ("FRONTEND", "React"),
    ("DATABASE", "Oracle"),
    ("MESSAGING", "Kafka"),
]

PROJECT_TITLE = ("PROJECT", ["Hydra Display", "Launcher"])
PROJECT = [
    ("PLATFORM", "Windows"),
    ("LANGUAGE", "C#"),
    ("BINARY", "180 KB"),
    ("RUNTIME", ".NET 4.8"),
]
SCREENS = [("TV", "BIG PICTURE"), ("MONITOR", "TRAY")]

THEMES = {
    "light": {"bg": "#E9EFE5", "ink": "#1D1F1C", "muted": "#8B9187", "soft": "#C9D0C4"},
    "dark": {"bg": "#131512", "ink": "#E3E9DF", "muted": "#80877C", "soft": "#3A3F37"},
}

# ---- LAYOUT ----------------------------------------------------------------

W, H = 880, 578
PAD = 48
ADV = 0.6  # DM Mono advance width, in em


def width(text, size):
    return len(text) * size * ADV


class Svg:
    def __init__(self):
        self.parts = []
        self.chars = {400: set(), 500: set()}

    def text(self, x, y, s, size, weight=400, cls="ink", anchor="start"):
        self.chars[weight].update(s)
        self.parts.append(
            f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" '
            f'class="{cls}" text-anchor="{anchor}">{escape(s)}</text>'
        )

    def rect(self, x, y, w, h, r=0, cls="line"):
        self.parts.append(
            f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" class="{cls}"/>'
        )

    def line(self, x1, y1, x2, y2, cls="line"):
        self.parts.append(f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" class="{cls}"/>')


def readings(svg, x, y, rows):
    for i, (label, value) in enumerate(rows):
        top = y + 36 + i * 54
        svg.text(x, top, label, 12, 500)
        svg.text(x, top + 30, value, 28)
        assert x + width(value, 28) < x + 172, value


def panel(svg, x, y, w, h, title, subtitle, rows):
    svg.rect(x, y, w, h, 28)
    svg.text(x + 24, y + 34, title, 14, 500)
    for i, s in enumerate(subtitle):
        svg.text(x + 24, y + 54 + i * 17, s, 13, cls="muted")
    readings(svg, x + w - 196, y, rows)


def stack_drawing(svg, x, y):
    # Four layers, front to back: interface, API, messaging, data.
    for i in range(4):
        top = y + i * 26
        svg.rect(x, top, 132, 18, 9)
        for j in range(1, 12):
            svg.line(x + 11 * j, top + 5, x + 11 * j, top + 13, "hair")


def screen(svg, x, y, w, h, label, mode):
    svg.text(x + w / 2, y - 10, label, 11, cls="muted", anchor="middle")
    svg.rect(x, y, w, h, 3)
    for j in range(1, 6):
        svg.line(x + w * j / 6, y, x + w * j / 6, y + h, "hair")
    for j in range(1, 4):
        svg.line(x, y + h * j / 4, x + w, y + h * j / 4, "hair")
    svg.line(x + w / 2, y + h, x + w / 2, y + h + 8)
    svg.line(x + w / 2 - 12, y + h + 8, x + w / 2 + 12, y + h + 8)
    svg.text(x + w / 2, y + h + 28, mode, 11, cls="muted", anchor="middle")


def build():
    svg = Svg()
    svg.rect(1, 1, W - 2, H - 2, 40)

    svg.text(PAD, 60, HANDLE, 18)
    svg.text(W - PAD, 60, LOCATION, 13, 500, anchor="end")

    svg.text(PAD, 136, NAME, 52)

    top, ph = 168, 80
    svg.rect(PAD, top, W - 2 * PAD, ph, ph / 2)
    svg.text(PAD + 34, top + 53, ROLE, 34)
    sx = PAD + 34 + width(ROLE, 34) + 40
    for i, s in enumerate(SUMMARY):
        svg.text(sx, top + 36 + i * 22, s, 16)
        assert sx + width(s, 16) < W - PAD - 30, s

    py, pw, phh = 272, (W - 2 * PAD - 24) / 2, 258
    panel(svg, PAD, py, pw, phh, STACK_TITLE[0], STACK_TITLE[1], STACK)
    stack_drawing(svg, PAD + 24, py + 132)

    x2 = PAD + pw + 24
    panel(svg, x2, py, pw, phh, PROJECT_TITLE[0], PROJECT_TITLE[1], PROJECT)
    for i, (label, mode) in enumerate(SCREENS):
        screen(svg, x2 + 24 + i * 82, py + 144, 70, 44, label, mode)

    return svg


def font_face(weight, chars):
    name = "DMMono-Regular" if weight == 400 else "DMMono-Medium"
    font = TTFont(FONTS / f"{name}.woff2")
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = []
    sub = subset.Subsetter(opts)
    sub.populate(text="".join(sorted(chars)))
    sub.subset(font)
    font.flavor = "woff2"
    buf = io.BytesIO()
    font.save(buf)
    data = base64.b64encode(buf.getvalue()).decode()
    return (
        f"@font-face{{font-family:'DM Mono';font-weight:{weight};"
        f"src:url(data:font/woff2;base64,{data}) format('woff2');}}"
    )


def render(svg, theme):
    c = THEMES[theme]
    css = (
        "".join(font_face(w, ch) for w, ch in svg.chars.items())
        + f"text{{font-family:'DM Mono',ui-monospace,monospace;fill:{c['ink']}}}"
        + f".muted{{fill:{c['muted']}}}"
        + f".line{{fill:none;stroke:{c['ink']};stroke-width:1.25}}"
        + f".hair{{stroke:{c['soft']};stroke-width:1}}"
    )
    body = "\n".join(svg.parts)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" role="img" aria-label="{escape(NAME)}, {escape(ROLE)}">\n'
        f"<style>{css}</style>\n"
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="40" fill="{c["bg"]}"/>\n'
        f"{body}\n</svg>\n"
    )


def main():
    svg = build()
    for theme in THEMES:
        out = ROOT / "assets" / f"header-{theme}.svg"
        out.write_text(render(svg, theme), encoding="utf-8")
        print(f"{out.relative_to(ROOT)}  {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
