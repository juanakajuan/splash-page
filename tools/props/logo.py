"""python3 logo.py   the game logo and app icon, assets/brand/*.png: SPLASH bursts out of the panel, PAGE is inked on the paper."""
from __future__ import annotations

import math
import random

import cairo
import numpy as np

from contract import BRAND_DIR
from ink2d import Canvas, Path, Pt, ell, poly, rr, smooth, sticker
from palette import *
from words import Style, envelope, layout, path_of

LOGO, ICON = (1600, 980), (512, 512)


def splat(cx: float, cy: float, rx: float, ry: float, arms: int, seed: int) -> list[Path]:
    """An ink splash: round-ended arms of uneven reach, plus the drops they threw."""
    rng = random.Random(seed)
    pts: list[Pt] = []
    drops: list[Path] = []
    step = 2 * math.pi / arms

    def at(a: float, q: float) -> Pt:
        co, si = math.cos(a), math.sin(a)
        sq = (abs(co) ** 2.8 + abs(si) ** 2.8) ** (-1 / 2.8)  # superellipse, so the splash shows past the corners of the page
        return (cx + rx * q * co * sq, cy + ry * q * si * sq)

    for i in range(arms):
        a = step * (i + rng.uniform(-0.18, 0.18))
        k = rng.uniform(0.96, 1.04) if i % 2 else rng.uniform(1.06, 1.15)
        for da, q in ((-0.5, 0.84), (-0.25, 0.88), (-0.17, k * 0.96), (0, k), (0.17, k * 0.96), (0.25, 0.88)):
            pts.append(at(a + da * step, q))
        if i % 2 == 0 and math.sin(a) > -0.2:  # drops above that would land on the letters
            r = rng.uniform(0.04, 0.065) * ry
            drops.append(ell(*at(a, k + 0.13), r * 1.15, r))
    return [smooth(pts, k=0.8), *drops]


def page(c: Canvas, w: float, h: float, panel_h: float, focus: Pt, curl: float, pen: float) -> None:
    """A comic page at the origin: one inked panel with a sunburst, blank paper under it, bottom right corner turning over."""
    sheet = poly([(0, 0), (w, 0), (w, h - curl), (w - curl, h), (0, h)])
    c.shape(sheet, WHITE, PAPER, pen, (pen, pen))
    m = w * 0.045
    panel = rr(m, m, w - 2 * m, panel_h - m)
    with c.clip(panel):
        c.fill(panel, CYAN)
        n, far = 18, 3 * w
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 0.5) / n
            c.fill(poly([focus, (focus[0] + far * math.cos(a), focus[1] + far * math.sin(a)), (focus[0] + far * math.cos(b), focus[1] + far * math.sin(b))]), "#6fd8f2")
        c.dots(panel, BLUE, w * 0.024, w * 0.0105, 0, 45, 90)
    c.line(panel, None, pen * 0.8)
    fold: Path = [("M", (w, h - curl)), ("C", (w - curl * 0.35, h - curl * 1.02, w - curl * 0.8, h - curl * 1.12, w - curl * 1.08, h - curl * 1.12)),
                  ("C", (w - curl * 0.98, h - curl * 0.75, w - curl * 0.96, h - curl * 0.35, w - curl, h)), ("Z", ())]
    c.shape(fold, YELLOW, GOLD, pen, (pen, pen))


def letters(c: Canvas, st: Style, pen: float) -> None:
    """Extruded, inked and two-toned lettering; every weight follows from the pen width."""
    word = layout(st)
    paths = [path_of(cs) for cs in word]
    dx, dy = st.shift
    steps = 24
    for grow, col in ((pen * 2.5, INK), (pen * 0.3, st.shadow)):
        for i in range(steps, -1, -1):
            with c.at(dx * i / steps, dy * i / steps):
                for p in paths:
                    c.fill(p, col)
                    c.line(p, col, grow)
    for p in paths:
        c.line(p, None, pen * 2.2)
    for cs, p in zip(word, paths, strict=True):
        pts = np.concatenate(cs)
        (x0, y0), (x1, y1) = pts.min(0), pts.max(0)
        c.fill(p, st.fill)
        with c.clip(p):
            ym = y0 + (y1 - y0) * st.split
            low = smooth([(x0 - 60, ym + pen), ((x0 + x1) / 2, ym - pen), (x1 + 60, ym + pen * 0.6), (x1 + 60, y1 + 90), (x0 - 60, y1 + 90)], k=0.6)
            c.fill(low, st.low)
            c.dots(rr(x0, ym - pen * 6, x1 - x0, pen * 6), st.low, pen * 1.5, 0, pen * 0.62, 45, 90)
            c.c.push_group()  # hard white glint: the letter minus itself nudged down-right
            c.fill(p, "#ffffff")
            c.c.set_operator(cairo.OPERATOR_DEST_OUT)
            with c.at(pen * 0.62, pen * 0.75):
                c.fill(p, INK)
            c.c.pop_group_to_source()
            c.c.paint()
        c.line(p, None, pen * 0.5)


def ink_splash(c: Canvas, blobs: list[Path], pen: float) -> None:
    for p in blobs:
        c.shape(p, MAGENTA, "#a81f6b", pen, (pen * 1.4, pen * 1.6), "#ff7fb0")


def logo() -> Canvas:
    c = Canvas(*LOGO, 3)
    ink_splash(c, splat(800, 610, 625, 262, 18, 4), 11)
    with c.at(280, 80, -3):
        page(c, 1030, 770, 455, (515, 260), 160, 12)
    letters(c, Style("SPLASH", YELLOW, "#ff9a1e", "#8f1838", "", "", envelope(lambda u: 0.10 * np.sin(math.pi * u) - 0.05 * u, lambda u: 1 - 0.17 * np.sin(math.pi * u) - 0.05 * u, 0.02),
                     box=(75, 125, 1500, 560), letters=[(4, 0, 1), (2, 0, 1), (0, 0, 1), (0, 0, 1), (-2, 0, 1), (-4, 0, 1)], shift=(20, 24)), 15)
    letters(c, Style("PAGE", "#ff4a3d", "#c4202f", DBLUE, "", "", envelope(lambda u: 0.14 - 0.14 * np.sin(math.pi * u) - 0.04 * u, lambda u: 1 - 0.04 * u, 0.02),
                     box=(425, 535, 1115, 815), shift=(16, 19)), 14)
    return c


def icon() -> Canvas:
    c = Canvas(*ICON, 4)
    ink_splash(c, splat(256, 290, 205, 172, 14, 5)[:1], 9)
    with c.at(80, 58, -5):
        page(c, 340, 400, 318, (170, 165), 92, 10)
    letters(c, Style("S", YELLOW, "#ff9a1e", "#8f1838", "", "", envelope(lambda u: 0 * u, lambda u: 0 * u + 1, 0.05), box=(112, 40, 384, 452), letters=[(4, 0, 1)], shift=(15, 18)), 12)
    return c


if __name__ == "__main__":
    BRAND_DIR.mkdir(exist_ok=True)
    sticker(logo(), 0, 9).save(BRAND_DIR / "logo.png")
    sticker(icon(), 0, 7).save(BRAND_DIR / "icon.png")
