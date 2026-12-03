"""Builds assets/header.svg: name and description over generated abstract art.

Edit the CONTENT block, then run from the repository root:

    pip install fonttools brotli numpy pillow
    python tools/header.py

The background is rendered with numpy from a fixed seed and embedded as a
JPEG. The text stays vector, set in Noto Serif (static instance at wdth 62.5,
wght 900), subset and embedded, because GitHub serves README images without
access to external fonts.
"""

import base64
import io
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "tools" / "fonts" / "NotoSerif-CondensedBlack.woff2"

# ---- CONTENT ---------------------------------------------------------------

# (text, squeeze): each line is sized to the block width, then compressed
# horizontally by `squeeze`, as in a title card.
LINES = [
    ("ENZO", 0.80),
    ("FARIAS", 0.86),
    ("FULL STACK DEVELOPER.", 0.92),
    ("C#/.NET, REACT, ORACLE AND KAFKA.", 0.95),
]
SEED = 11

# ---- LAYOUT ----------------------------------------------------------------

W, H = 880, 420
SCALE = 2  # background pixels per SVG unit
BLOCK_X, BLOCK_W = 56, 330
GAPS = [10, 16, 12]
INK = "#F3EFE6"

# ---- BACKGROUND ------------------------------------------------------------


def blob(X, Y, cx, cy, sx, sy, angle=0.0):
    c, s = np.cos(angle), np.sin(angle)
    xr = (X - cx) * c + (Y - cy) * s
    yr = -(X - cx) * s + (Y - cy) * c
    return np.exp(-0.5 * ((xr / sx) ** 2 + (yr / sy) ** 2))


def light_leak(X, Y, cx, cy, sx, sy, angle, power, shift):
    """White core with an orange fringe on one side and a blue one on the other."""
    out = np.zeros(X.shape + (3,))
    core = blob(X, Y, cx, cy, sx * 0.5, sy * 0.5, angle)
    warm = blob(X, Y, cx + shift * 1.4, cy - shift * 0.5, sx, sy, angle)
    cold = blob(X, Y, cx - shift * 1.8, cy + shift * 0.6, sx * 0.9, sy, angle)
    out += core[..., None] * np.array([1.0, 0.96, 0.9])
    out += warm[..., None] * np.array([1.0, 0.42, 0.10]) * 1.1
    out += cold[..., None] * np.array([0.08, 0.28, 1.0]) * 1.2
    return out * power


def curtain(X, Y, rng):
    """Vertical bands of colour seen through a dotted, wavy screen."""
    hgt, wid = X.shape
    field = np.zeros(X.shape + (3,))
    bands = [
        (1.28, 0.06, (1.0, 0.40, 0.08), 1.0),
        (1.40, 0.035, (0.15, 0.70, 0.72), 1.0),
        (1.52, 0.05, (1.0, 0.86, 0.70), 0.8),
        (1.64, 0.03, (1.0, 0.14, 0.10), 0.9),
        (1.75, 0.06, (0.18, 0.66, 0.74), 1.0),
        (1.89, 0.07, (1.0, 0.46, 0.12), 1.1),
        (2.03, 0.04, (1.0, 0.70, 0.40), 0.7),
    ]
    sway = 0.03 * np.sin(Y * 5.0 + 1.3) + 0.015 * np.sin(Y * 13.0)
    for x0, w, col, power in bands:
        along = 0.55 + 0.45 * np.sin(Y * rng.uniform(2.5, 4.5) + rng.uniform(0, 6))
        band = np.exp(-0.5 * ((X - x0 - sway) / w) ** 2) * along
        field += band[..., None] * np.array(col) * power

    # Dot screen in pixel space, rows offset like a hex grid, with a ripple.
    py, px = np.mgrid[0:hgt, 0:wid].astype(float)
    step = 9.0
    px = px + 3.0 * np.sin(py / 23.0) + 2.0 * np.sin(px / 61.0)
    row = np.round(py / (step * 0.87))
    off = (row % 2) * step / 2
    col = np.round((px - off) / step)
    dx = px - (col * step + off)
    dy = py - row * step * 0.87
    dist = np.hypot(dx, dy)
    lum = np.clip(field.max(axis=2), 0, 1)
    radius = step * (0.12 + 0.36 * lum)
    dots = np.clip((radius - dist) / 1.4 + 0.5, 0, 1)

    # Each dot gets its own tint, so the screen reads as specks of colour
    h = np.sin(row * 127.1 + col * 311.7) * 43758.5453
    h = h - np.floor(h)
    tints = np.array([(1.0, 0.45, 0.12), (0.25, 0.75, 0.80), (1.0, 0.18, 0.12), (1.0, 1.0, 0.95)])
    pick = tints[np.minimum((h * 4).astype(int), 3)]
    mix = 0.35 * (1 - lum)[..., None]
    color = field * (1 - mix) + pick * lum[..., None] * mix
    return color * (0.02 + 1.4 * dots[..., None])


def background():
    hgt, wid = H * SCALE, W * SCALE
    rng = np.random.default_rng(SEED)
    y, x = np.mgrid[0:hgt, 0:wid].astype(float)
    Y = y / hgt
    X = x / hgt  # same unit on both axes; X runs 0 .. W/H

    img = np.zeros((hgt, wid, 3))
    img += np.array([0.030, 0.028, 0.040])

    # Cold glow behind the text so the left side is not flat black
    img += blob(X, Y, 0.35, 0.75, 0.55, 0.35)[..., None] * np.array([0.015, 0.03, 0.075])

    # Window light, top right
    for i in range(3):
        cy = 0.05 + i * 0.13
        img += light_leak(X, Y, 1.82 + i * 0.05, cy, 0.17, 0.02, -0.12, 0.42 - i * 0.1, 0.02)

    # Soft leaks across the middle and lower half
    img += light_leak(X, Y, 1.02, 0.86, 0.11, 0.09, 0.4, 0.75, 0.035)
    img += light_leak(X, Y, 1.22, 0.42, 0.07, 0.05, 0.2, 0.45, 0.025)
    img += light_leak(X, Y, 1.50, 0.66, 0.05, 0.035, 0.3, 0.35, 0.02)

    # Dotted curtain, faded in from the left
    fade = np.clip((X - 1.05) / 0.35, 0, 1) ** 1.6
    img += curtain(X, Y, rng) * fade[..., None] * 0.72

    # Tone map, vignette, grain
    img = 1 - np.exp(-img * 1.6)
    vign = 0.4 + 0.6 * blob(X, Y, 1.4, 0.5, 1.1, 0.75)
    img *= vign[..., None]
    img += rng.normal(0, 0.022, img.shape)
    img = np.clip(img, 0, 1) ** 0.95

    im = Image.fromarray((img * 255).astype(np.uint8), "RGB")
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=84, optimize=True, progressive=True)
    return base64.b64encode(buf.getvalue()).decode(), len(buf.getvalue())


# ---- TEXT ------------------------------------------------------------------

_font = TTFont(FONT)
CAP = _font["OS/2"].sCapHeight / _font["head"].unitsPerEm


def em_width(s):
    cmap, hmtx = _font.getBestCmap(), _font["hmtx"]
    return sum(hmtx[cmap[ord(ch)]][0] for ch in s) / _font["head"].unitsPerEm


def text_block():
    """Each line sized so its squeezed width equals the block width."""
    rows, y = [], 0.0
    for i, (s, squeeze) in enumerate(LINES):
        size = BLOCK_W / (em_width(s) * squeeze)
        y += size * CAP
        rows.append((s, size, y))
        if i < len(GAPS):
            y += GAPS[i]
    top = (H - y) / 2
    out = []
    for s, size, base in rows:
        out.append(
            f'<text x="{BLOCK_X}" y="{top + base:.1f}" font-size="{size:.1f}" '
            f'textLength="{BLOCK_W}" lengthAdjust="spacingAndGlyphs">{escape(s)}</text>'
        )
    return "\n".join(out)


def font_face():
    f = TTFont(FONT)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern"]
    sub = subset.Subsetter(opts)
    sub.populate(text="".join(sorted({c for s, _ in LINES for c in s})))
    sub.subset(f)
    f.flavor = "woff2"
    buf = io.BytesIO()
    f.save(buf)
    data = base64.b64encode(buf.getvalue()).decode()
    return f"@font-face{{font-family:'EF';src:url(data:font/woff2;base64,{data}) format('woff2');}}"


def main():
    bg, size = background()
    css = font_face() + f"text{{font-family:'EF',serif;fill:{INK}}}"
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="Enzo Farias, full stack developer">\n'
        f"<style>{css}</style>\n"
        f'<image width="{W}" height="{H}" preserveAspectRatio="none" href="data:image/jpeg;base64,{bg}"/>\n'
        f"{text_block()}\n</svg>\n"
    )
    out = ROOT / "assets" / "header.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"{out.relative_to(ROOT)}  {out.stat().st_size // 1024} KB (background {size // 1024} KB)")


if __name__ == "__main__":
    main()
