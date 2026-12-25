"""python3 icons.py [names...]   draws assets/icons/*.png (on a 128 grid, saved at 512 px)."""
from __future__ import annotations

import math
import sys
from collections.abc import Callable, Sequence

import numpy as np

from contract import ICON_SCALE, ICONS, ICONS_DIR
from ink2d import Canvas, Path, Pt, ell, mix, poly, rr, shade_of, smooth, star, sticker, svg
from palette import *

LEATHER, SKIN, STEEL_L = "#b4542b", "#ffcf9e", "#c9d3ea"
PURPLE, ACID, ORANGE = "#7d4bbd", "#9ccc3c", "#f0802a"


# -- shared motifs ----------------------------------------------------------------
def burst(c: Canvas, col: str = YELLOW, col2: str = ORANGE, n: int = 12, r: float = 59, rot: float = 6) -> None:
    """Backdrop that marks an evolution."""
    j = (0, 0.03, -0.1, 0, 0.02, 0.04, -0.06, -0.03)
    c.shape(star(64, 64, n, r, r * 0.76, rot, j), col2, w=3.2, d=(0, 0))
    c.fill(star(64, 64, n, r * 0.84, r * 0.66, rot, j), col)


def speed(c: Canvas, lines: Sequence[tuple[float, float, float, float]], w: float = 4.6, col: str = INK) -> None:
    for x0, y0, x1, y1 in lines:
        c.line(poly([(x0, y0), (x1, y1)], False), col, w)


def spark(c: Canvas, x: float, y: float, r: float, col: str = WHITE, w: float = 2.6) -> None:
    c.shape(star(x, y, 4, r, r * 0.34), col, w=w, d=(0, 0))


def gloss(c: Canvas, x: float, y: float, rx: float, ry: float, rot: float = -30, col: str = WHITE) -> None:
    with c.at(x, y, rot):
        c.fill(ell(0, 0, rx, ry), col)


def fist(c: Canvas, glove: str = GOLD, cuff: str = RED, trim: str = WHITE) -> None:
    """Fist punching right, centred on 0,0, about 80 wide."""
    c.shape(svg("M-46 -20 L-22 -16 L-22 20 L-46 25 Z"), cuff)
    c.shape(rr(-51, -25, 13, 54, 5), trim)
    c.shape(smooth([(-27, -18), (-10, -29), (12, -30), (24, -22), (24, 18), (10, 29), (-12, 27), (-27, 19)], k=0.9), glove)
    for i, (y, x, h) in enumerate(((-32, 8, 17), (-16, 12, 17), (0, 11, 16), (15, 6, 15))):
        c.shape(rr(x, y, 27, h, 7.5), glove, d=(2.6, 3.2), hi=mix(glove, WHITE, 0.55))
    c.shape(smooth([(-16, -10), (-2, -17), (14, -12), (18, -4), (12, 3), (0, 1), (-8, 8), (-18, 6)]), glove, hi=mix(glove, WHITE, 0.55))


def bolt(c: Canvas, col: str = YELLOW, hi: str | None = "#fff3b0", w: float = 3.6) -> None:
    """Lightning, about 50 x 92, centred."""
    c.shape(poly([(8, -46), (-24, 6), (-5, 6), (-14, 46), (25, -10), (5, -10), (22, -46)]), col, "#f59a1b", hi=hi, w=w)


def moth(c: Canvas, w: float = 3.6, rings: bool = True) -> None:
    """Moth disc seen from above, nose up, about 96 wide."""
    for sx in (-1, 1):
        with c.at(sx=sx):
            c.shape(smooth([(2, 4), (22, 6), (37, 20), (33, 34), (20, 38), (8, 28)]), LEATHER, w=w)
            c.shape(smooth([(2, -8), (18, -28), (40, -31), (48, -20), (44, -2), (28, 9), (2, 10)]), CREAM, mix(CREAM, LEATHER, 0.35), w=w)
            c.line(smooth([(43, -24), (38, -6), (24, 3)], False), LEATHER, w * 1.1)
            if rings:
                c.shape(ell(30, -13, 9.5), CYAN, w=w * 0.8, d=(0, 0))
                c.fill(ell(30, -13, 4), WHITE)
                c.fill(ell(21, 24, 4.5), YELLOW)
            c.line(smooth([(3, -20), (8, -32), (18, -39)], False), INK, w * 0.95)
    c.shape(smooth([(0, -24), (7, -16), (7, 4), (4, 24), (0, 32), (-4, 24), (-7, 4), (-7, -16)]), DGOLD, w=w)


def sunshield(c: Canvas, r: float = 48, n: int = 10, w: float = 3.6) -> None:
    c.shape(ell(0, 0, r), CYAN, hi="#a5ecff", w=w)
    c.shape(ell(0, 0, r * 0.76), "#fff6cf", mix("#fff6cf", GOLD, 0.4), w=w * 0.8)
    with c.clip(ell(0, 0, r * 0.76)):
        for i in range(n):
            a = 2 * math.pi * i / n
            b = math.pi / n / 1.9
            c.fill(poly([(0, 0), (r * math.sin(a - b), -r * math.cos(a - b)), (r * math.sin(a + b), -r * math.cos(a + b))]), GOLD)
    c.line(ell(0, 0, r * 0.76), INK, w * 0.8)
    c.shape(ell(0, 0, r * 0.3), YELLOW, "#f59a1b", hi=WHITE, w=w)


def drop(c: Canvas, col: str, hi: str, w: float = 3.6) -> None:
    """Ink drop about 60 x 84, centred."""
    c.shape(svg("M0 -46 C6 -26 30 -8 30 14 C30 32 17 42 0 42 C-17 42 -30 32 -30 14 C-30 -8 -6 -26 0 -46 Z"), col, w=w)
    c.line(smooth([(-18, 12), (-16, 23), (-8, 31)], False), hi, w * 1.4)
    c.fill(ell(-17, 2, 3), hi)


def bottle(c: Canvas) -> None:
    """Round ink flask, about 64 x 92, centred."""
    c.shape(rr(-9, -48, 18, 16, 4), WOOD)
    c.shape(rr(-15, -36, 30, 11, 4), "#bff0fb")
    body = svg("M-10 -26 C-10 -14 -34 -8 -34 13 C-34 32 -20 44 0 44 C20 44 34 32 34 13 C34 -8 10 -14 10 -26 Z")
    c.shape(body, "#bff0fb", "#7fcfe8")
    with c.clip(body):
        c.fill(svg("M-40 6 Q-24 -4 -8 5 Q10 14 40 2 L40 50 L-40 50 Z"), "#2b2453")
        c.fill(svg("M8 50 Q34 40 34 8 L44 8 L44 50 Z"), INK)
        c.line(smooth([(-40, 6), (-24, 0), (-8, 5), (14, 9), (40, 2)], False), INK, 3)
    c.line(body)
    c.line(smooth([(-25, 12), (-22, 25), (-13, 34)], False), WHITE, 4.6)


def splat(cx: float, cy: float, r: float, seed: int = 0, n: int = 9) -> Path:
    pts: list[Pt] = []
    for i in range(n):
        a = 2 * math.pi * (i + 0.18 * math.sin(i * 7.3 + seed)) / n
        k = r * (1.0 + 0.22 * math.sin(i * 4.1 + seed * 2.7))
        for da, q in ((-0.13, 0.62), (-0.09, k / r * 0.92), (0.0, k / r * 1.08), (0.09, k / r * 0.92), (0.13, 0.62)):
            pts.append((cx + r * q * math.cos(a + da * 9 / n * 1.6), cy + r * q * math.sin(a + da * 9 / n * 1.6)))
    return smooth(pts, k=0.9)


def kid(c: Canvas, helmet: str = RED, trim: str = YELLOW, cape: str = CYAN, skin: str = SKIN) -> None:
    """Sidekick bust: far too big helmet, grin, cape. About 76 x 88, centred."""
    c.shape(smooth([(-34, 46), (-30, 24), (-12, 18), (12, 18), (30, 24), (34, 46)], k=0.8), cape)
    c.shape(svg("M-14 46 L-10 24 L10 24 L14 46 Z"), WHITE)
    c.shape(smooth([(-24, -4), (-22, 16), (0, 30), (22, 16), (24, -4), (0, -12)]), skin)
    c.line(smooth([(-9, 17), (0, 21), (10, 15)], False), INK, 3.2)
    c.shape(svg("M-38 4 C-42 -30 -22 -48 0 -48 C22 -48 42 -30 38 4 L24 6 C14 -2 -14 -2 -24 6 Z"), helmet, hi=mix(helmet, WHITE, 0.55))
    c.shape(rr(-41, -4, 82, 12, 6), trim)
    for sx in (-1, 1):
        c.fill(ell(sx * 9.5, 10.5, 3.6, 4.6), INK)
    c.shape(star(0, -24, 5, 14, 6), trim, w=2.8, d=(1.5, 1.5))


def comic(c: Canvas, w: float, h: float, cover: str) -> None:
    """Closed comic book centred on 0,0."""
    c.shape(rr(-w / 2 + 5, -h / 2 + 5, w, h, 2), PAPER)
    c.shape(rr(-w / 2, -h / 2, w, h, 2), cover)
    c.line(poly([(-w / 2 + 5, -h / 2 + 2), (-w / 2 + 5, h / 2 - 2)], False), INK, 2)


def coin(c: Canvas, r: float, w: float = 3.6) -> None:
    c.shape(ell(0, 0, r), GOLD, DGOLD, hi="#fff0a8", w=w)
    c.line(ell(0, 0, r * 0.74), DGOLD, w * 0.7)
    c.shape(star(0, r * 0.03, 5, r * 0.54, r * 0.24), "#ffe98a", GOLD, w=w * 0.75, d=(1.6, 1.8))


def rock(c: Canvas, x: float, y: float, r: float, col: str = "#a9a3b8", rot: float = 0) -> None:
    with c.at(x, y, rot):
        c.shape(poly([(-r, r * 0.2), (-r * 0.5, -r * 0.8), (r * 0.5, -r * 0.7), (r, 0), (r * 0.5, r * 0.8), (-r * 0.5, r * 0.75)]), col, w=3)


def mask_eyes(c: Canvas, col: str, eye: str, angry: bool = True) -> None:
    """Domino mask about 100 wide."""
    c.shape(smooth([(-50, -12), (-28, -20), (0, -11), (28, -20), (50, -12), (44, 10), (24, 18), (6, 8), (-6, 8), (-24, 18), (-44, 10)]), col, hi=mix(col, WHITE, 0.45))
    for sx in (-1, 1):
        with c.at(sx=sx):
            p = smooth([(10, 0), (24, -8 if angry else -9), (38, -11 if angry else -4), (34, 6), (20, 8)], k=0.8)
            c.shape(p, eye, eye, w=3, d=(0, 0))


# -- weapons ----------------------------------------------------------------------
def punch(c: Canvas) -> None:
    speed(c, [(9, 40, 26, 42), (6, 64, 20, 64), (9, 88, 26, 86)], 5)
    with c.at(71, 64, -8, 1.06):
        fist(c)


def knockout(c: Canvas) -> None:
    burst(c, YELLOW, RED, 13)
    with c.at(62, 68, -20, 1.14):
        fist(c, "#ff5a3c", BLUE, GOLD)
    for x, y, r, rot in ((26, 30, 13, -12), (96, 104, 12, 14), (52, 17, 9, 8)):
        c.shape(star(x, y, 5, r, r * 0.45, rot), WHITE, w=3, d=(1.4, 1.4))


def laser(c: Canvas) -> None:
    c.shape(poly([(40, 36), (52, 26), (120, 88), (98, 118)]), RED, "#b81d3c")
    c.fill(poly([(46, 38), (51, 33), (110, 92), (102, 104)]), "#ffb1a0")
    c.shape(star(100, 98, 9, 24, 12, 10), YELLOW, "#f59a1b")
    c.fill(star(100, 98, 9, 11, 6, 10), WHITE)
    with c.at(44, 38, 12):
        c.shape(smooth([(-36, 0), (-18, -20), (12, -23), (36, -4), (20, 20), (-12, 20)]), BLUE, hi="#8ea6ff")
        c.shape(smooth([(-22, 1), (-4, -13), (24, -6), (12, 11), (-8, 11)]), WHITE, "#cfe0ff", w=3.2)
        c.shape(ell(5, -1, 8.5), RED, w=3, d=(1.5, 1.5))
        c.fill(ell(2.5, -3.5, 2.6), WHITE)


def redeye(c: Canvas) -> None:
    burst(c, ORANGE, "#8f1838", 14)
    for a, w in ((-24, 0.55), (26, 0.55), (0, 1.0)):
        with c.at(46, 44, 45 + a):
            c.shape(poly([(12, -11 * w), (92 - 14 * (1 - w), -23 * w), (92 - 14 * (1 - w), 23 * w), (12, 11 * w)]), RED, "#b81d3c")
            c.fill(poly([(14, -4 * w), (92 - 14 * (1 - w), -11 * w), (92 - 14 * (1 - w), 11 * w), (14, 4 * w)]), "#ffe2c4")
    with c.at(103, 103):
        c.shape(star(0, 0, 9, 22, 11, 10), YELLOW, "#f59a1b")
        c.fill(star(0, 0, 9, 10, 5, 10), WHITE)
    with c.at(46, 43, 14, 1.18):
        c.shape(smooth([(-38, 0), (-18, -22), (14, -25), (38, -4), (20, 22), (-12, 22)]), "#33307a", hi="#8f8cf0")
        c.shape(smooth([(-25, 2), (-6, -9), (27, -7), (13, 13), (-9, 13)]), "#ff4636", "#b81d3c", w=3.2)
        c.shape(ell(5, 2, 8.5), YELLOW, "#f59a1b", w=3, d=(1.5, 1.5))
        c.fill(ell(5, 2, 2.6, 6.5), INK)
        c.line(poly([(-24, -17), (31, -9)], False), INK, 7)


def bolt_icon(c: Canvas) -> None:
    speed(c, [(16, 52, 30, 56), (14, 82, 27, 78), (113, 46, 99, 50), (114, 76, 101, 73)], 4.6)
    with c.at(64, 64, 6, 1.16):
        bolt(c)


def thunderhead(c: Canvas) -> None:
    burst(c, CYAN, BLUE, 13)
    for x, y, r, s in ((33, 82, 12, 0.62), (97, 82, -8, 0.62), (65, 84, 4, 0.8)):
        with c.at(x, y, r, s):
            bolt(c)
    c.shape(smooth([(16, 56), (18, 40), (33, 36), (42, 20), (64, 15), (84, 23), (92, 36), (110, 41), (113, 57), (98, 66), (64, 63), (30, 67)]), "#5a4fa0", "#332c6b", hi="#b9a9f0", d=(4, 7))
    c.line(smooth([(44, 44), (54, 34), (66, 38)], False), INK, 3.2)
    c.line(smooth([(76, 46), (86, 42), (94, 50)], False), INK, 3.2)


def disc(c: Canvas) -> None:
    c.line(smooth([(12, 84), (28, 106), (56, 117)], False), INK, 4.6)
    c.line(smooth([(116, 46), (108, 24), (90, 12)], False), INK, 4.6)
    with c.at(63, 65, 24, 1.05):
        moth(c)


def swarm(c: Canvas) -> None:
    burst(c, "#8fe6c8", "#1f7f7a", 13)
    for x, y, r, s in ((30, 41, -26, 0.62), (98, 41, 26, 0.62), (64, 82, 0, 0.86)):
        with c.at(x, y, r, s):
            moth(c, 3 if s < 0.7 else 3.4)


def shield(c: Canvas) -> None:
    with c.at(64, 64):
        sunshield(c, 52)


def bulwark(c: Canvas) -> None:
    burst(c, "#8fe6ff", BLUE, 14)
    for x, y, r in ((32, 74, -14), (96, 74, 14)):
        with c.at(x, y, r):
            sunshield(c, 27, 8, 3.2)
    kite = svg("M64 14 C76 22 90 24 101 23 C104 62 94 94 64 114 C34 94 24 62 27 23 C38 24 52 22 64 14 Z")
    c.shape(kite, CYAN, hi="#c9f5ff")
    inner = svg("M64 26 C74 32 84 34 91 34 C92 62 84 86 64 101 C44 86 36 62 37 34 C44 34 54 32 64 26 Z")
    with c.clip(inner):
        c.fill(inner, "#fff6cf")
        for i in range(12):
            a, b = math.radians(i * 30), 0.135
            c.fill(poly([(64, 60), (64 + 70 * math.sin(a - b), 60 - 70 * math.cos(a - b)), (64 + 70 * math.sin(a + b), 60 - 70 * math.cos(a + b))]), GOLD)
    c.line(inner, INK, 3)
    c.shape(ell(64, 60, 14), YELLOW, "#f59a1b", hi=WHITE)


def boot(c: Canvas, col: str = "#a9a3b8") -> None:
    """Stone slipper stamping down, about 76 x 70."""
    c.shape(svg("M-26 -44 L4 -46 L8 -4 L-26 0 Z"), col, hi=mix(col, WHITE, 0.6))
    c.line(poly([(-14, -40), (-8, -26), (-16, -16)], False), INK, 2.6)
    c.shape(svg("M-32 26 L-32 -2 C-20 -10 6 -10 14 -4 C34 0 46 10 46 26 Z"), RED, hi="#ff9a8a")
    c.shape(ell(24, 0, 9.5), WHITE, w=3.2, d=(2.5, 2.5))
    c.shape(rr(-35, 20, 84, 10, 4), PAPER)


def stomp(c: Canvas) -> None:
    c.shape(poly([(8, 98), (24, 90), (104, 90), (121, 98), (108, 117), (84, 111), (66, 119), (42, 111), (18, 117)]), "#c98a55")
    c.line(poly([(64, 92), (57, 101), (68, 107), (63, 116)], False), INK, 3.4)
    c.line(poly([(38, 92), (30, 102), (33, 110)], False), INK, 3.2)
    c.line(poly([(90, 92), (98, 100), (94, 109)], False), INK, 3.2)
    with c.at(60, 62, 0, 1.08):
        boot(c)
    speed(c, [(12, 66, 14, 80), (118, 62, 115, 78), (24, 20, 24, 40), (78, 14, 78, 34)], 4.8)


def tectonic(c: Canvas) -> None:
    burst(c, ORANGE, "#b81d3c", 13)
    c.shape(poly([(26, 98), (52, 84), (80, 84), (104, 98), (84, 117), (44, 117)]), YELLOW, "#ff7a2b", d=(0, 6))
    c.shape(poly([(4, 88), (36, 78), (56, 88), (50, 102), (56, 120), (20, 118)]), "#8a5a3c")
    c.shape(poly([(124, 88), (92, 78), (74, 88), (81, 100), (74, 120), (108, 118)]), "#8a5a3c")
    rock(c, 18, 60, 11, rot=15)
    rock(c, 111, 58, 12, rot=-20)
    rock(c, 100, 28, 8, rot=40)
    with c.at(60, 57, 0, 1.12):
        boot(c, "#c2bad4")


def inkbomb(c: Canvas) -> None:
    c.shape(splat(64, 88, 40, 2, 10), "#2b2453", INK, w=3.6)
    with c.at(65, 58, 14, 1.04):
        bottle(c)
    spark(c, 101, 24, 12, YELLOW)


def blackflood(c: Canvas) -> None:
    burst(c, MAGENTA, "#6b1550", 13)
    with c.at(80, 40, 38, 0.74):
        bottle(c)
    wave = svg("M5 112 C6 78 16 44 44 38 C62 35 74 48 68 60 C62 70 50 64 52 56 C40 60 40 80 58 86 C80 92 100 74 122 84 C124 98 123 108 121 116 C90 122 36 122 5 112 Z")
    c.shape(wave, "#2f2660", INK, hi="#8f7fe0", d=(3, 9))
    c.line(smooth([(24, 100), (42, 107), (64, 103)], False), "#8f7fe0", 4)
    c.line(smooth([(78, 106), (92, 101), (106, 104)], False), "#8f7fe0", 4)
    c.shape(ell(99, 68, 5.5), "#2f2660", w=3)
    c.shape(ell(24, 32, 5), "#2f2660", w=3)


def sidekick(c: Canvas) -> None:
    with c.at(64, 65, -4, 1.14):
        kid(c)


def duo(c: Canvas) -> None:
    burst(c, YELLOW, MAGENTA, 13)
    with c.at(39, 68, -8, 0.82):
        kid(c, CYAN, WHITE, YELLOW, "#a86b43")
    with c.at(89, 66, 8, 0.88):
        kid(c)
    c.shape(star(64, 22, 5, 15, 6.6), WHITE, w=3.2, d=(1.6, 1.6))


def speed_dart(c: Canvas, body: str = BLUE, body_sh: str = DBLUE, trim: str = YELLOW,
               trim_sh: str = "#f59a1b", stripe: str = "#b5f0ff", w: float = 3.6) -> None:
    for sy in (-1, 1):
        c.shape(poly([(-34, sy * 5), (-46, sy * 23), (-16, sy * 17), (-4, sy * 5)]), trim, trim_sh, hi=mix(trim, WHITE, 0.55), w=w)
    c.shape(svg("M-43 0 L-22 -11 C-6 -13 8 -12 22 -8 L48 0 L22 8 C8 12 -6 13 -22 11 Z"),
            body, body_sh, hi=mix(body, WHITE, 0.5), w=w)
    c.shape(poly([(8, -11), (48, 0), (8, 11), (16, 0)]), trim, trim_sh, hi=mix(trim, WHITE, 0.65), w=w)
    c.fill(poly([(-26, 0), (-15, -4), (6, -4), (10, 0), (6, 4), (-15, 4)]), stripe)


def _reticle_ring(c: Canvas, rx: float = 26, ry: float = 40) -> None:
    for deg in (45, 135, 225, 315):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        p = poly([(rx * 0.62 * ca, ry * 0.62 * sa), (rx * 1.24 * ca, ry * 1.24 * sa)], False)
        c.line(p, INK, 9.2)
        c.line(p, CYAN, 4.2)
    c.line(ell(0, 0, rx, ry), INK, 13.8)
    c.line(ell(0, 0, rx, ry), CYAN, 7.6)
    c.line(ell(0, 0, rx, ry), "#c4f7ff", 2.4)
    c.line(ell(0, 0, rx * 0.54, ry * 0.54), INK, 6.8)
    c.line(ell(0, 0, rx * 0.54, ry * 0.54), "#9ef3ff", 2.8)


def tag(c: Canvas) -> None:
    with c.at(64, 64, -38):
        with c.at(8, 0):
            _reticle_ring(c, 24, 38)
        speed(c, [(-61, -18, -42, -18), (-61, 18, -42, 18)], 4.8)
        for y, x0, x1 in ((-8, -56, -40), (0, -64, -44), (8, -56, -40)):
            p = poly([(x0, y), (x1, y)], False)
            c.line(p, INK, 7.6)
            c.line(p, WHITE, 3.0)
        with c.at(4, 0, 0, 1.04):
            speed_dart(c)
        with c.clip(rr(-68, -64, 76, 128)):
            with c.at(8, 0):
                _reticle_ring(c, 24, 38)
        spark(c, 46, -24, 9.5, WHITE)
        spark(c, 52, 20, 8.5, YELLOW)


def _ring_shard(c: Canvas, a0: float, a1: float, rx: float, ry: float, thick: float, off: Pt = (0, 0), w: float = 3.2) -> None:
    steps = 6
    outer: list[Pt] = []
    inner: list[Pt] = []
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        ca, sa = math.cos(a), math.sin(a)
        outer.append((off[0] + (rx + thick / 2) * ca, off[1] + (ry + thick / 2) * sa))
        inner.append((off[0] + (rx - thick / 2) * ca, off[1] + (ry - thick / 2) * sa))
    c.shape(poly(outer + list(reversed(inner))), CYAN, "#1483b5", hi="#c4f7ff", w=w, d=(2.4, 2.6))


def afterburn(c: Canvas) -> None:
    burst(c, ORANGE, RED, 13)
    with c.at(62, 65, -38):
        _ring_shard(c, -62, -12, 34, 46, 9.5, (6, -5))
        _ring_shard(c, 12, 64, 34, 46, 9.5, (6, 5))
    with c.at(48, 41, -55, 0.72):
        speed_dart(c, CYAN, "#1483b5", YELLOW, "#f59a1b", WHITE, 3.2)
    with c.at(82, 80, -21, 0.72):
        speed_dart(c, YELLOW, "#f59a1b", BLUE, DBLUE, WHITE, 3.2)
    with c.at(68, 59, -38, 0.98):
        speed_dart(c, BLUE, DBLUE, YELLOW, "#f59a1b", "#9ef3ff", 3.4)
    with c.at(62, 65, -38):
        _ring_shard(c, 114, 168, 34, 46, 9.5, (-6, 6))
        _ring_shard(c, 192, 246, 34, 46, 9.5, (-6, -6))
    spark(c, 22, 48, 10.5, WHITE)
    spark(c, 108, 50, 10.5, YELLOW)
    spark(c, 46, 108, 9, WHITE)
    spark(c, 92, 18, 9, YELLOW)


# -- passives ---------------------------------------------------------------------
def muscle(c: Canvas) -> None:
    c.shape(poly([(74, 26), (90, 6), (98, 10), (84, 30)]), CYAN)
    c.shape(svg("M30 40 L98 40 L90 117 L38 117 Z"), "#ffb9cd", "#e8809f", hi=WHITE)
    c.shape(rr(24, 24, 80, 18, 6), RED, hi="#ff9a8a")
    c.shape(ell(64, 78, 24), WHITE, "#e6dcf0", w=3.2, d=(2.5, 2.5))
    c.shape(smooth([(48, 90), (47, 70), (52, 61), (60, 60), (61, 68), (56, 72), (58, 78), (68, 70), (79, 75), (82, 86), (72, 94), (58, 95)], k=0.85), SKIN, w=3)


def cape(c: Canvas) -> None:
    c.shape(smooth([(40, 24), (26, 60), (8, 96), (22, 104), (38, 98), (50, 112), (68, 102), (86, 116), (98, 102), (118, 102), (104, 70), (88, 24), (64, 32)], k=0.8), RED, "#a81f2b", hi="#ff8a7a", d=(5, 3))
    for p in ([(52, 38), (46, 68), (38, 92)], [(66, 40), (68, 72), (68, 94)], [(80, 38), (90, 70), (98, 92)]):
        c.line(smooth(p, False), INK, 3.4)
    c.shape(smooth([(36, 20), (50, 12), (64, 18), (78, 12), (92, 20), (88, 34), (64, 40), (40, 34)]), "#ff5a4a")
    c.shape(ell(64, 32, 10.5), GOLD, hi="#fff0a8")


def armor(c: Canvas) -> None:
    legs = svg("M32 24 L96 24 C102 56 104 86 102 116 L74 116 L65 62 L54 116 L26 116 C24 86 26 56 32 24 Z")
    c.shape(legs, BLUE, DBLUE, hi="#8ea6ff")
    with c.clip(legs):
        for i in range(-3, 12):
            c.line(poly([(i * 14 - 20, 50), (i * 14 + 46, 116)], False), "#16266b", 2.2)
            c.line(poly([(i * 14 + 46, 50), (i * 14 - 20, 116)], False), "#16266b", 2.2)
    c.line(legs)
    c.shape(svg("M30 24 L98 24 L102 50 C86 50 74 58 70 70 L58 70 C54 58 42 50 26 50 Z"), RED, hi="#ff9a8a")
    c.shape(rr(27, 14, 74, 14, 5), GOLD, hi="#fff0a8")
    for x in (39, 90):
        c.shape(rr(x - 13, 74, 26, 22, 9), STEEL_L, hi=WHITE)


def battery(c: Canvas) -> None:
    with c.at(64, 65, 12):
        c.shape(rr(-13, -54, 26, 14, 4), STEEL_L)
        c.shape(rr(-32, -43, 64, 96, 10), CYAN, hi="#b5f0ff")
        c.shape(svg("M-32 -20 L-32 -33 C-32 -40 -28 -43 -22 -43 L22 -43 C28 -43 32 -40 32 -33 L32 -20 Z"), GOLD, hi="#fff0a8")
        with c.at(0, 17, -6, 0.68):
            bolt(c)
    speed(c, [(10, 40, 21, 45), (8, 66, 19, 66), (119, 58, 108, 60), (116, 86, 106, 82)], 4.4)


def magnifier(c: Canvas) -> None:
    with c.at(54, 52, -42):
        c.shape(rr(-9, 38, 18, 40, 7), LEATHER, hi="#e89a68")
        c.shape(rr(-7, 32, 14, 12, 2), GOLD)
    c.shape(ell(54, 52, 43), GOLD, hi="#fff0a8")
    c.shape(ell(54, 52, 32), "#c9f3ff", "#8fd8ee", w=3.4)
    c.shape(star(55, 54, 5, 21, 9.5), RED, w=3.2)
    c.line(smooth([(30, 50), (34, 38), (44, 29)], False), WHITE, 5)


def portal(c: Canvas, x: float, y: float, r: float, col: str) -> None:
    c.shape(ell(x, y, r, r * 1.05), col, w=3, d=(0, 0))
    c.line(smooth([(x + r * 0.55, y + r * 0.1), (x, y + r * 0.6), (x - r * 0.6, y), (x, y - r * 0.55), (x + r * 0.3, y - r * 0.05), (x, y + r * 0.2)], False), WHITE, 3)


def multiverse(c: Canvas) -> None:
    cols = (("#ffe9b0", 0), ("#f3cf86", 1), ("#ffe9b0", 0), ("#f3cf86", 1))
    for i, (col, _) in enumerate(cols):
        x0, x1 = 10 + i * 27, 37 + i * 27
        a, b = (24, 38) if i % 2 == 0 else (38, 24)
        c.shape(poly([(x0, a), (x1, b), (x1, b + 74), (x0, a + 74)]), col, w=3.4, d=(0, 0))
    c.line(smooth([(28, 86), (46, 96), (62, 78), (72, 62), (88, 56)], False), RED, 4)
    portal(c, 30, 60, 15.5, MAGENTA)
    portal(c, 93, 50, 17, CYAN)
    portal(c, 72, 92, 12.5, PURPLE)


HEART = svg("M0 42 C-14 28 -46 10 -46 -14 C-46 -30 -34 -40 -22 -40 C-11 -40 -3 -33 0 -24 C3 -33 11 -40 22 -40 C34 -40 46 -30 46 -14 C46 10 14 28 0 42 Z")


def healing(c: Canvas) -> None:
    c.shape(smooth([(64, 8), (94, 14), (116, 38), (120, 68), (106, 100), (76, 119), (42, 116), (16, 94), (8, 62), (20, 28)]), "#c8f7b0", "#8fd873", hi=WHITE)
    c.fill(smooth([(64, 20), (88, 26), (104, 46), (107, 68), (95, 91), (72, 106), (46, 104), (26, 86), (20, 62), (30, 36)]), "#e9ffd9")
    for x, y, r in ((30, 88, 5), (98, 92, 6), (100, 36, 5), (28, 40, 4)):
        c.shape(ell(x, y, r), "#6fc24a", w=2.6, d=(0, 0))
    with c.at(64, 65, 0, 0.8):
        c.shape(HEART, MAGENTA, "#a81a63", hi="#ff9cc4")
    c.shape(rr(58, 47, 12, 32, 2), WHITE, w=0, d=(0, 0))
    c.fill(rr(48, 57, 32, 12, 2), WHITE)


def goggles(c: Canvas) -> None:
    c.shape(smooth([(4, 58), (20, 46), (108, 46), (124, 58), (122, 80), (104, 84), (24, 84), (6, 80)]), LEATHER)
    c.shape(rr(54, 54, 20, 14, 3), STEEL_L)
    for x in (36, 92):
        c.shape(ell(x, 64, 30), STEEL_L, "#8a90b8", hi=WHITE)
        c.shape(ell(x, 64, 21), YELLOW, "#ff9a2b", w=3.4)
        c.line(smooth([(x - 13, 64), (x - 10, 55), (x - 2, 50)], False), WHITE, 5)
    for sx, x in ((-1, 54), (1, 74)):
        c.line(smooth([(x, 42), (x + sx * 7, 24), (x + sx * 22, 14)], False), INK, 4.6)
        for px, py in ((x + sx * 4, 32), (x + sx * 10, 22), (x + sx * 18, 16)):
            c.line(poly([(px, py), (px + sx * 2, py - 9)], False), INK, 3.4)


def magnet(c: Canvas) -> None:
    with c.at(62, 72, 35):
        c.shape(svg("M-40 -34 L-40 4 C-40 28 -22 44 0 44 C22 44 40 28 40 4 L40 -34 L18 -34 L18 4 C18 14 10 21 0 21 C-10 21 -18 14 -18 4 L-18 -34 Z"), RED, "#a81f2b", hi="#ff9a8a")
        for x in (-41, 17):
            c.shape(rr(x, -40, 24, 21, 2), STEEL_L, hi=WHITE)
        for x in (-29, 29):
            speed(c, [(x - 8, -50, x - 11, -60), (x + 7, -50, x + 10, -60)], 4.4)
    spark(c, 78, 18, 10, YELLOW)


# -- shop -------------------------------------------------------------------------
def training(c: Canvas) -> None:
    with c.at(64, 64, -32):
        c.shape(rr(-30, -7, 60, 14, 3), STEEL_L, hi=WHITE)
        for sx in (-1, 1):
            with c.at(sx=sx):
                c.shape(rr(46, -10, 12, 20, 4), STEEL)
                c.shape(rr(34, -24, 15, 48, 6), "#4a4f78", hi="#9aa3d8")
                c.shape(rr(19, -34, 18, 68, 7), RED, hi="#ff9a8a")


def vitamins(c: Canvas) -> None:
    c.shape(rr(26, 34, 62, 82, 12), ORANGE, "#c4501a", hi="#ffc48a")
    c.shape(rr(22, 14, 70, 24, 6), WHITE, "#cfcbe0")
    for x in range(32, 88, 11):
        c.line(poly([(x, 19), (x, 33)], False), INK, 2.4)
    c.shape(rr(26, 56, 62, 40, 1), WHITE, "#e6dcf0")
    c.fill(rr(51, 61, 12, 30, 1), "#2fae5a")
    c.fill(rr(42, 70, 30, 12, 1), "#2fae5a")
    with c.at(92, 98, -28):
        c.shape(rr(-24, -11, 48, 22, 11), RED, hi="#ff9a8a")
        c.shape(svg("M0 -11 L13 -11 C27 -11 27 11 13 11 L0 11 Z"), YELLOW, "#f59a1b")


def spandex(c: Canvas) -> None:
    c.line(svg("M64 26 C64 18 74 18 74 11 C74 4 62 4 60 10"), INK, 4.4)
    c.shape(poly([(64, 22), (92, 36), (36, 36)]), WOOD, w=3.2)
    c.shape(svg("M42 32 L50 32 C54 42 74 42 78 32 L86 32 L116 52 L104 72 L92 64 L90 90 L72 90 L64 82 L56 90 L38 90 L36 64 L24 72 L12 52 Z"), BLUE, DBLUE, hi="#8ea6ff")
    c.shape(svg("M38 86 L56 80 L72 80 L90 86 L92 118 L70 118 L64 98 L58 118 L36 118 Z"), BLUE, DBLUE)
    c.shape(svg("M37 78 L91 78 L92 90 C80 92 72 98 70 106 L58 106 C56 98 48 92 36 90 Z"), YELLOW, "#f59a1b")
    c.shape(star(64, 58, 5, 16, 7), YELLOW, w=3, d=(1.6, 1.6))


def coffee(c: Canvas) -> None:
    for x in (40, 58, 76):
        c.line(smooth([(x, 34), (x - 6, 26), (x + 4, 18), (x - 2, 9)], False), INK, 8)
    for x in (40, 58, 76):
        c.line(smooth([(x, 34), (x - 6, 26), (x + 4, 18), (x - 2, 9)], False), WHITE, 3.4)
    c.line(svg("M88 56 C120 48 122 96 86 94"), INK, 17)
    c.line(svg("M88 56 C120 48 122 96 86 94"), RED, 9.5)
    c.shape(svg("M18 44 L98 44 L92 104 C90 114 84 118 76 118 L40 118 C32 118 26 114 24 104 Z"), RED, "#a81f2b", hi="#ff9a8a")
    c.shape(ell(58, 45, 40, 10.5), WHITE, "#d8d2e4")
    c.fill(ell(58, 46.5, 32, 6.6), "#6b3a22")
    c.shape(star(58, 84, 5, 20, 9), YELLOW, w=3, d=(1.8, 1.8))


def sneakers(c: Canvas) -> None:
    speed(c, [(6, 40, 26, 40), (4, 60, 20, 60), (6, 80, 18, 80)], 5)
    c.shape(svg("M30 28 C40 34 52 32 60 24 C66 40 78 54 100 60 C116 64 122 74 121 90 L28 90 C24 70 26 46 30 28 Z"), RED, "#a81f2b", hi="#ff9a8a")
    c.shape(svg("M92 58 C112 62 122 72 121 90 L96 90 C98 78 96 68 88 62 Z"), WHITE, "#d8d2e4")
    c.shape(svg("M24 88 L122 88 C124 100 118 106 108 106 L34 106 C26 106 22 98 24 88 Z"), WHITE, "#cfcbe0")
    c.line(poly([(30, 98), (116, 98)], False), CYAN, 3.6)
    for x, y in ((61, 42), (70, 51), (80, 59)):
        c.line(poly([(x - 6, y + 7), (x + 6, y - 5)], False), INK, 7)
        c.line(poly([(x - 6, y + 7), (x + 6, y - 5)], False), WHITE, 3.4)
    with c.at(44, 68):
        with c.at(s=0.4):
            bolt(c, YELLOW, None, 2.8)


def glove(c: Canvas) -> None:
    with c.at(64, 62, 6):
        c.shape(svg("M-26 34 L26 34 L32 56 L-32 56 Z"), RED, hi="#ff9a8a")
        c.shape(rr(-30, 24, 60, 14, 5), WHITE, "#cfcbe0")
        for x, y, h, r in ((-23, -34, 50, -8), (-7.5, -46, 58, -2), (8.5, -43, 56, 4), (23, -28, 44, 11)):
            with c.at(x, y, r):
                c.shape(rr(-8, 0, 16, h, 8), GOLD, DGOLD, hi="#fff0a8", d=(2.6, 2.6))
        with c.at(-28, 14, -48):
            c.shape(rr(-8, -26, 17, 34, 8), GOLD, DGOLD, hi="#fff0a8")
        c.shape(smooth([(-28, -4), (0, -10), (28, -4), (29, 14), (24, 28), (-24, 28), (-30, 14)], k=0.8), GOLD, DGOLD)
        c.fill(rr(-24, -10, 46, 16, 4), GOLD)
        c.shape(star(0, 10, 5, 13, 5.8), WHITE, w=3, d=(1.4, 1.4))


def reroll(c: Canvas) -> None:
    for a in (0, 180):
        with c.at(64, 64, a):
            c.line(svg("M-52 6 C-54 -28 -26 -54 8 -50"), INK, 16)
            c.line(svg("M-52 6 C-54 -28 -26 -54 8 -50"), CYAN, 8.8)
            c.shape(poly([(6, -66), (36, -46), (2, -33)]), CYAN, w=3.6, d=(0, 0))
            c.line(svg("M-52 6 C-54 -28 -26 -54 8 -50"), CYAN, 8.8)
    with c.at(64, 65, -12, 0.98):
        c.shape(poly([(0, -34), (32, -19), (0, -3), (-32, -19)]), WHITE, WHITE)
        c.shape(poly([(-32, -19), (0, -3), (0, 34), (-32, 17)]), "#ffe0e0", "#ffe0e0")
        c.shape(poly([(32, -19), (0, -3), (0, 34), (32, 17)]), "#d9b8d0", "#d9b8d0")
        c.fill(ell(0, -19, 7, 4.2), RED)
        for x, y in ((-24, -4), (-8, 18), (-16, 7)):
            c.fill(ell(x, y, 3.6, 4.8), INK)
        for x, y in ((9, 6), (23, 9), (9, 22), (23, -4)):
            c.fill(ell(x, y, 3.3, 4.6), INK)


def two(c: Canvas, col: str = RED) -> None:
    c.shape(svg("M-20 -14 C-20 -34 20 -36 21 -13 C22 0 6 8 0 14 L22 14 L22 30 L-22 30 L-22 16 C-10 2 4 -4 4 -12 C4 -19 -4 -18 -4 -10 Z"), col, w=3.6, hi=mix(col, WHITE, 0.5))


def sequel(c: Canvas) -> None:
    for sx in (-1, 1):
        with c.at(64 + sx * 26, 66, sx=sx):
            c.shape(svg("M0 -14 C14 -34 34 -34 36 -24 C38 -18 34 -14 34 -14 C38 -8 34 0 28 0 C30 6 24 13 17 12 C14 18 6 20 0 18 Z"), WHITE, "#c4d3f2")
            c.line(smooth([(10, -8), (22, -14), (33, -14)], False), INK, 2.8)
            c.line(smooth([(10, 3), (19, 0), (28, 0)], False), INK, 2.8)
    with c.at(64, 74, 0):
        comic(c, 58, 80, YELLOW)
        c.fill(rr(-22, -34, 46, 9), BLUE)
        with c.at(1, 8, -4, 0.98):
            two(c)
    c.line(ell(64, 18, 24, 7.5), INK, 9.6)
    c.line(ell(64, 18, 24, 7.5), YELLOW, 4)


def live_wire(c: Canvas) -> None:
    cord = svg("M50 78 C20 77 6 99 26 110 C50 125 85 88 102 110")
    c.line(cord, INK, 17)
    c.line(cord, RED, 9)
    with c.at(62, 59, 36):
        for x in (-15, 15):
            c.shape(rr(x - 6, -48, 12, 29, 3), GOLD, w=4)
        c.shape(rr(-12, 14, 24, 24, 4), DARK)
        c.shape(rr(-30, -20, 60, 45, 18), CYAN, BLUE, hi=GLINT, w=5)
        c.shape(rr(-35, -26, 70, 14, 4), WHITE)
        speed(c, [(-13, -2, 13, -2), (-9, 7, 9, 7)], 4)
    spark(c, 110, 44, 14, YELLOW)
    spark(c, 47, 16, 10, YELLOW)


def aftershock(c: Canvas) -> None:
    c.shape(ell(64, 90, 57, 19), ORANGE, DRED, w=5)
    c.shape(ell(64, 86, 37, 10), INK)
    c.shape(svg("M53 89 L14 40 L46 53 L39 9 L70 45 L95 16 L88 57 L118 43 L76 89 Z"), RED, DRED, w=5)
    c.fill(svg("M59 87 L40 61 L59 69 L56 43 L73 67 L92 60 L72 87 Z"), YELLOW)
    for x, y in ((14, 65), (109, 22), (23, 19)):
        c.shape(poly([(x - 7, y), (x, y - 7), (x + 7, y + 5), (x - 4, y + 6)]), STEEL, w=3)


def collectors_edition(c: Canvas) -> None:
    c.shape(svg("M6 28 L64 42 L122 28 L122 104 L74 112 Q64 124 54 112 L6 104 Z"), RED, DRED, w=5)
    for side in (0, 1):
        x = 116 if side else 12
        mid = 90 if side else 38
        c.shape(svg(f"M64 35 Q{mid} 15 {x} 22 L{x} 94 Q{mid} 88 64 104 Z"), PAPER, TAN, w=4)
        c.fill(rr(mid - 17, 41, 34, 26, 2), CYAN if side else MAGENTA)
        speed(c, [(mid - 16, 76, mid + 15, 76), (mid - 16, 84, mid + 6, 84)], 3)
    spark(c, 64, 34, 31, YELLOW, 4)
    spark(c, 100, 14, 11)


def flash_cell(c: Canvas) -> None:
    with c.at(64, 64, 20):
        c.shape(rr(-15, 22, 30, 32, 8), STEEL, DARK, w=5)
        speed(c, [(-17, 36, 17, 36), (-15, 45, 15, 45)], 4)
        c.shape(svg("M-18 27 C-18 12 -37 11 -37 -15 C-37 -62 37 -62 37 -15 C37 11 18 12 18 27 Z"), YELLOW, ORANGE, hi=WHITE, w=5)
        spark(c, 0, -10, 24, WHITE, 3)
        speed(c, [(-46, -24, -56, -30), (46, -24, 56, -30), (-44, 6, -54, 11), (44, 6, 54, 11), (0, -58, 0, -68)], 6)


def agent(c: Canvas) -> None:
    with c.at(63, 64, -12):
        c.shape(rr(-48, -50, 11, 110, 4), GOLD, w=4)
        c.shape(ell(-43, -50, 9, 9), YELLOW)
        c.shape(poly([(-36, -45), (64, -6), (-36, 32)]), MAGENTA, DRED, w=5)
        c.shape(star(-5, -7, 5, 23, 11), YELLOW, w=3)
        c.fill(rr(-34, -40, 6, 66, 2), WHITE)


def fan_mail(c: Canvas) -> None:
    with c.at(72, 48, 14):
        c.shape(rr(-42, -27, 84, 56, 3), "#bfe9ff", "#86c4ea")
    with c.at(60, 72, -6):
        c.shape(rr(-50, -33, 100, 68, 3), PAPER, "#e0cba0")
        c.line(poly([(-50, 35), (-10, 2)], False), INK, 3)
        c.line(poly([(50, 35), (10, 2)], False), INK, 3)
        c.shape(poly([(-50, -33), (50, -33), (0, 13)]), WHITE, "#e8d8b4")
        with c.at(0, 4, 0, 0.44):
            c.shape(HEART, MAGENTA, "#a81a63", hi="#ff9cc4", w=3.4)
    with c.at(24, 24, -16, 0.3):
        c.shape(HEART, RED, w=3)
    with c.at(42, 13, 12, 0.18):
        c.shape(HEART, RED, w=2.8)


def royalty(c: Canvas) -> None:
    c.shape(smooth([(42, 48), (26, 62), (14, 90), (24, 114), (64, 119), (104, 114), (114, 90), (102, 62), (86, 48)]), "#d9a45e", "#a86b34", hi="#ffd9a0")
    c.shape(rr(38, 40, 52, 12, 6), RED, hi="#ff9a8a")
    c.shape(poly([(42, 38), (32, 10), (50, 22), (64, 6), (78, 22), (96, 10), (86, 38)]), YELLOW, "#f59a1b", hi=WHITE)
    for x, y in ((32, 10), (64, 7), (96, 10)):
        c.shape(ell(x, y + 1, 4.6), RED, w=2.8, d=(1, 1))
    with c.at(64, 84):
        coin(c, 24, 3.4)


# -- editor's notes ---------------------------------------------------------------
def villains(c: Canvas) -> None:
    for sx in (-1, 1):
        with c.at(64, 0, sx=sx):
            c.shape(svg("M18 32 C26 30 30 18 28 6 C46 14 52 32 44 50 Z"), "#f7d9a0")
    c.shape(smooth([(64, 20), (94, 28), (108, 54), (102, 86), (80, 114), (64, 119), (48, 114), (26, 86), (20, 54), (34, 28)]), PURPLE, "#4c2b80", hi="#c9a4f5")
    for sx in (-1, 1):
        with c.at(64, 0, sx=sx):
            c.shape(poly([(5, 63), (38, 44), (34, 65), (18, 70)]), ACID, ACID, w=3.6, d=(0, 0))
            c.fill(ell(19, 62, 3.6), INK)
            c.line(poly([(4, 54), (40, 36)], False), INK, 6)
    mouth = svg("M34 78 C48 86 80 86 94 78 C92 98 80 108 64 108 C48 108 36 98 34 78 Z")
    c.shape(mouth, WHITE, "#dcd6ec")
    with c.clip(mouth):
        for x in (46, 58, 70, 82):
            c.line(poly([(x, 76), (x, 110)], False), INK, 2.8)
        c.line(smooth([(36, 92), (64, 98), (92, 92)], False), INK, 2.8)
    c.line(mouth)


def monochrome(c: Canvas) -> None:
    pal = smooth([(64, 12), (100, 22), (118, 54), (106, 82), (84, 82), (76, 94), (84, 110), (66, 118), (30, 106), (10, 74), (14, 40), (36, 18)])
    c.shape(pal, "#e4e2ea", "#a7a4b4", hi=WHITE)
    blobs = ((38, 42, "#14121f"), (66, 32, "#55525f"), (94, 48, "#85828f"), (30, 70, "#b9b6c2"))
    for x, y, col in blobs:
        c.shape(ell(x, y, 11.5), col, w=3, d=(2, 2))
    c.shape(ell(50, 94, 10, 8), WHITE, "#d0cddb", w=3.2)
    with c.at(92, 88, 38):  # the brush holds the last drop of colour
        c.shape(rr(-5, -6, 10, 42, 4), WOOD)
        c.shape(rr(-7, -16, 14, 13, 2), STEEL_L)
        c.shape(svg("M-7 -16 C-12 -28 -2 -34 0 -44 C6 -34 12 -28 7 -16 Z"), MAGENTA)


def rushed(c: Canvas) -> None:
    speed(c, [(5, 46, 24, 46), (3, 68, 18, 68), (5, 90, 24, 90)], 5)
    c.shape(rr(62, 5, 22, 14, 4), RED)
    with c.at(73, 70, 42):
        c.shape(rr(-6, -59, 12, 12, 3), RED)
    c.shape(ell(73, 70, 46), RED, "#a81f2b", hi="#ff9a8a")
    c.shape(ell(73, 70, 34.5), WHITE, "#d8d2e4")
    c.fill(svg("M73 70 L73 38 C92 38 105 52 105 70 Z"), YELLOW)
    for i in range(12):
        a = math.radians(i * 30)
        r0 = 25 if i % 3 == 0 else 28
        c.line(poly([(73 + r0 * math.sin(a), 70 - r0 * math.cos(a)), (73 + 31 * math.sin(a), 70 - 31 * math.cos(a))], False), INK, 3)
    c.line(poly([(73, 70), (73, 44)], False), INK, 5)
    c.line(poly([(73, 70), (94, 70)], False), RED, 5)
    c.shape(ell(73, 70, 5.5), INK, w=0)


def person(c: Canvas, hat: str, coat: str, skin: str = SKIN, mouth: str = "o") -> None:
    """Civilian bust, about 64 x 84."""
    c.shape(smooth([(-32, 44), (-26, 20), (-8, 14), (8, 14), (26, 20), (32, 44)], k=0.8), coat)
    c.shape(poly([(-9, 15), (9, 15), (0, 32)]), WHITE, w=3, d=(0, 0))
    c.shape(smooth([(-19, -14), (-18, 6), (0, 19), (18, 6), (19, -14), (0, -22)]), skin)
    for sx in (-1, 1):
        c.fill(ell(sx * 7.5, -4, 2.9, 3.8), INK)
    if mouth == "o":
        c.fill(ell(0, 8, 4, 5), "#7d1f38")
    else:
        c.line(smooth([(-6, 6), (0, 10), (6, 6)], False), INK, 3)
    c.shape(svg("M-19 -14 C-20 -38 -10 -42 0 -36 C10 -42 20 -38 19 -14 Z"), hat, hi=mix(hat, WHITE, 0.45))
    c.shape(ell(0, -14, 31, 6.5), hat)
    c.line(poly([(-17, -22), (17, -22)], False), INK, 4)


def crowd(c: Canvas) -> None:
    with c.at(34, 54, -6, 0.86):
        person(c, "#4f8f5a", "#8fc48a", "#a86b43")
    with c.at(95, 54, 6, 0.86):
        person(c, MAGENTA, "#f7a3c6", "#ffcf9e")
    with c.at(64, 74, 0, 1.02):
        person(c, WOOD, TAN)


def bigpanel(c: Canvas) -> None:
    for a in (45, 135, 225, 315):
        with c.at(64, 64, a):
            c.shape(poly([(0, -78), (21, -53), (9, -53), (9, -34), (-9, -34), (-9, -53), (-21, -53)]), YELLOW, "#f59a1b")
    c.shape(rr(27, 27, 74, 74, 1), PAPER)
    pic = rr(34, 34, 60, 60)
    with c.clip(pic):
        c.fill(pic, CYAN)
        c.fill(ell(78, 50, 11), YELLOW)
        for x, y, w in ((34, 66, 15), (47, 54, 13), (59, 70, 14), (72, 62, 11), (82, 72, 14)):
            c.fill(rr(x, y, w, 40), BLUE)
    c.line(pic, INK, 3.4)


def doubleink(c: Canvas) -> None:
    with c.at(84, 52, 10, 0.94):
        drop(c, MAGENTA, "#ffb3d2")
    with c.at(44, 72, -6, 1.04):
        drop(c, CYAN, "#c9f5ff")


def foil(c: Canvas) -> None:
    with c.at(62, 65, -8):
        comic(c, 74, 98, "#dfe6ff")
        r = rr(-37, -49, 74, 98, 2)
        with c.clip(r):
            for i, col in enumerate(("#ff8fb8", "#ffd36e", "#a8f0a0", "#7fe3ff", "#b8a0ff", "#ff8fb8", "#ffe58a", "#a8f0a0")):
                c.fill(poly([(-60 + i * 21, 60), (-39 + i * 21, 60), (1 + i * 21, -60), (-20 + i * 21, -60)]), col)
        c.line(r)
        c.fill(rr(-29, -41, 58, 14), INK)
        c.shape(star(0, 11, 5, 27, 12), WHITE, "#c9d0f5", w=3.4)
    spark(c, 104, 24, 17)
    spark(c, 20, 100, 14)
    spark(c, 24, 26, 9)


def crossover(c: Canvas) -> None:
    burst(c, YELLOW, ORANGE, 14, 57)
    with c.at(42, 64, -20):
        comic(c, 48, 72, RED)
        c.fill(rr(-17, -30, 36, 9), YELLOW)
        with c.at(2, 8, 0, 0.38):
            mask_eyes(c, WHITE, INK)
    with c.at(86, 64, 20):
        comic(c, 48, 72, BLUE)
        c.fill(rr(-17, -30, 36, 9), WHITE)
        with c.at(2, 9, 0, 0.42):
            bolt(c, YELLOW, None, 3)
    with c.at(64, 72, 45):
        c.shape(poly([(-6, -21), (6, -21), (6, -6), (21, -6), (21, 6), (6, 6), (6, 21), (-6, 21), (-6, 6), (-21, 6), (-21, -6), (-6, -6)]), WHITE, w=3.8, d=(0, 0))


def plate(col: str, dark: str, light: str) -> Callable[[Canvas], None]:
    """Bent metal printing plate: bolted steel rim, inked face with dots and a registration mark, one fat drip."""
    def draw(c: Canvas) -> None:
        with c.at(64, 62, -9):
            c.shape(svg("M-50 -44 C-22 -54 22 -36 50 -46 L50 42 C22 52 -22 34 -50 44 Z"), STEEL_L, "#8a90b8", hi=WHITE, d=(4, 5))
            for x, y in ((-43, -39), (43, -39), (-43, 36), (43, 35)):
                c.fill(ell(x, y, 3.4), INK)
            c.shape(smooth([(8, 30), (10, 44), (9, 54), (17, 62), (25, 54), (24, 44), (26, 30)], k=0.8), col, dark)
            c.shape(svg("M-36 -35 C-14 -42 14 -28 36 -35 L36 31 C14 38 -14 25 -36 32 Z"), col, dark, hi=light, d=(3, 4))
            c.dots(svg("M-33 0 C-12 -6 14 6 33 0 L33 28 C14 34 -14 22 -33 28 Z"), light, 9.5, 0.6, 3.6, 45, 90)
            for w, k in ((8.6, INK), (3.8, WHITE)):
                c.line(ell(0, -2, 15), k, w)
                c.line(poly([(-24, -2), (24, -2)], False), k, w)
                c.line(poly([(0, -26), (0, 22)], False), k, w)

    return draw


# -- misc -------------------------------------------------------------------------
def heart(c: Canvas) -> None:
    with c.at(64, 65, 0, 1.14):
        c.shape(HEART, RED, "#a81f3b", hi="#ff8f8f", d=(5, 5))
        gloss(c, -24, -20, 9, 5.5, -40)


def ink(c: Canvas) -> None:
    with c.at(64, 67, 0, 1.2):
        drop(c, "#3a3192", "#9fd8ff")


def hotdog(c: Canvas) -> None:
    with c.at(64, 65, -28):
        c.shape(rr(-50, -26, 100, 34, 17), "#f2ae58", "#c97a2c", hi="#ffdf9e")
        c.shape(rr(-59, -16, 118, 28, 14), "#d8432c", "#96261f", hi="#ff9a7a")
        c.shape(svg("M-50 2 C-40 9 40 9 50 2 C54 18 44 30 30 30 L-30 30 C-44 30 -54 18 -50 2 Z"), "#f2ae58", "#c97a2c")
        z = smooth([(-44, -4), (-31, -11), (-18, 1), (-5, -11), (8, 1), (21, -11), (34, 1), (45, -7)], False)
        c.line(z, INK, 10)
        c.line(z, YELLOW, 5.6)


def longbox(c: Canvas) -> None:
    for i, col in enumerate((RED, YELLOW, CYAN, MAGENTA, WHITE, BLUE)):
        x = 24 + i * 13
        c.shape(poly([(x, 62), (x + 5, 22 + (i % 3) * 5), (x + 22, 26 + (i % 3) * 5), (x + 18, 66)]), col, w=3.2, d=(2, 2))
    c.shape(poly([(12, 54), (92, 60), (92, 114), (16, 104)]), WHITE, "#d8d2e4")
    c.shape(poly([(92, 60), (116, 48), (112, 98), (92, 114)]), "#cfc4ad", "#a89a86")
    c.fill(poly([(14.5, 84), (90, 92), (90, 103), (16, 94)]), RED)
    c.shape(star(52, 80, 10, 20, 13, 5), YELLOW, w=3.2, d=(1.5, 1.5))
    c.shape(star(52, 80, 5, 10, 4.4), RED, w=0)


def skull(c: Canvas) -> None:
    c.shape(svg("M64 12 C96 12 112 34 110 60 C109 74 104 80 96 84 L94 98 L34 98 L32 84 C24 80 19 74 18 60 C16 34 32 12 64 12 Z"), WHITE, "#c9c2dc", d=(5, 5))
    c.shape(svg("M38 92 L90 92 L86 116 L42 116 Z"), WHITE, "#c9c2dc")
    for x in (52, 64, 76):
        c.line(poly([(x, 96), (x, 114)], False), INK, 3.2)
    for sx in (-1, 1):
        with c.at(64, 60, sx=sx):
            c.fill(smooth([(8, 2), (18, -13), (32, -10), (34, 6), (22, 15), (10, 11)]), INK)
            c.fill(ell(21, 2, 4.2), RED)
    c.fill(poly([(64, 72), (71, 85), (57, 85)]), INK)


def lock(c: Canvas) -> None:
    c.line(svg("M40 60 L40 40 C40 8 88 8 88 40 L88 60"), INK, 20)
    c.line(svg("M40 60 L40 40 C40 8 88 8 88 40 L88 60"), STEEL_L, 12.4)
    c.shape(rr(22, 54, 84, 64, 12), GOLD, DGOLD, hi="#fff0a8", d=(5, 5))
    c.fill(ell(64, 80, 10), INK)
    c.fill(poly([(60, 82), (68, 82), (72, 104), (56, 104)]), INK)


def coin_icon(c: Canvas) -> None:
    with c.at(64, 64):
        coin(c, 52)


def leap(c: Canvas) -> None:
    speed(c, [(8, 92, 30, 74), (18, 114, 42, 94), (44, 118, 60, 104)], 5)
    c.shape(smooth([(80, 40), (52, 40), (26, 54), (10, 50), (18, 68), (34, 74), (44, 88), (62, 78), (80, 64)], k=0.9), CYAN, "#1483b5", hi="#b5f0ff")
    c.shape(smooth([(70, 62), (54, 76), (42, 96), (52, 104), (66, 92), (84, 72)], k=0.8), RED)
    c.shape(smooth([(84, 72), (78, 90), (64, 94), (66, 106), (84, 106), (98, 84)], k=0.8), RED)
    c.shape(smooth([(70, 48), (84, 40), (98, 52), (94, 74), (80, 80), (68, 66)], k=0.9), RED, hi="#ff9a8a")
    c.shape(poly([(90, 44), (104, 24), (114, 32), (100, 56)]), RED)
    with c.at(110, 22, 32):
        c.shape(rr(-10, -10, 20, 18, 7), GOLD, w=3.4)
    c.shape(ell(84, 32, 13), SKIN)
    c.shape(svg("M70 32 C68 16 82 14 94 20 C98 24 97 28 96 30 L84 28 Z"), RED)


def blast(c: Canvas, rim: str = RED, rim_sh: str = "#a81f2b", col: str = YELLOW, sh: str = "#ffb01e") -> None:
    """Jagged two-tone backdrop that marks an ultimate."""
    c.shape(star(64, 64, 11, 58, 38, 8, (0, 0.05, -0.12, 0, 0.04, -0.03)), rim, rim_sh, w=3.6, d=(3, 3))
    c.shape(star(64, 64, 11, 45, 30, 8, (0, 0.05, -0.12, 0, 0.04, -0.03)), col, sh, w=3, d=(3, 3))


def ult(c: Canvas) -> None:
    blast(c)
    with c.at(66, 62, 9):
        c.shape(poly([(-11, -38), (13, -38), (7, 12), (-6, 12)]), WHITE, "#d8d2e4", w=4.2)
        c.shape(ell(0, 27, 9.5), WHITE, "#d8d2e4", w=4.2)


def ult_halftone(c: Canvas) -> None:
    """FULL BLEED: cyan, magenta and yellow shockwaves bursting past the edges of the page."""
    with c.at(64, 64, -8):
        c.shape(rr(-40, -54, 80, 108, 2), PAPER)
    jag = (0, 0.05, -0.12, 0, 0.04, -0.03)
    for r, col, sh in ((60, CYAN, "#1483b5"), (45, MAGENTA, "#a81a63"), (30, YELLOW, "#ffb01e")):
        c.shape(star(64, 64, 11, r, r * 0.7, 8, jag), col, sh, w=3.4, d=(3, 3))
    c.shape(star(64, 64, 8, 15, 8, 8), WHITE, w=2.8, d=(0, 0))


def ult_ampere(c: Canvas) -> None:
    """BLACKOUT: a dead light bulb with the lightning that killed it."""
    blast(c, BLUE, DBLUE, CYAN, "#1483b5")
    with c.at(64, 60, 10):
        c.shape(rr(-15, 30, 30, 24, 5), STEEL_L, "#8a90b8", hi=WHITE)
        for y in (38, 46):
            c.line(poly([(-15, y + 2), (15, y - 2)], False), INK, 3)
        c.shape(svg("M-16 32 C-17 20 -38 12 -38 -14 C-38 -36 -21 -51 0 -51 C21 -51 38 -36 38 -14 C38 12 17 20 16 32 Z"), "#3a3170", "#211b47", hi="#9d8ff0")
        with c.at(1, -10, 2, 0.8):
            bolt(c)


def ult_moth(c: Canvas) -> None:
    """LAMPLIGHT: a street lantern with moth discs wheeling round it."""
    blast(c, LEATHER, "#7d3218", YELLOW, "#ffb01e")
    c.shape(rr(58, 92, 12, 30, 2), DARK)
    c.shape(poly([(41, 44), (87, 44), (78, 90), (50, 90)]), "#fff6cf", "#ffd76a")
    c.shape(smooth([(64, 52), (74, 68), (70, 82), (58, 82), (54, 68)]), ORANGE, w=3)
    c.fill(ell(64, 76, 4, 6), YELLOW)
    c.shape(rr(46, 87, 36, 10, 3), DARK, hi="#8a8fc0")
    c.shape(svg("M34 46 C38 30 50 24 64 22 C78 24 90 30 94 46 Z"), DARK, hi="#8a8fc0")
    c.shape(ell(64, 18, 6), GOLD, w=3)
    for x, y, r, s in ((22, 44, -30, 0.44), (107, 60, 28, 0.44), (28, 98, -60, 0.4)):
        with c.at(x, y, r, s):
            moth(c, 2.6, False)


def ult_granite(c: Canvas) -> None:
    """GET OFF MY STREET: a stone fist coming down through the road."""
    blast(c, RED, "#a81f2b", YELLOW, "#ffb01e")
    c.shape(poly([(4, 88), (50, 80), (58, 96), (50, 106), (56, 122), (16, 116)]), "#5b6078", "#3a3d58", hi="#a9a6b4")
    c.shape(poly([(124, 88), (78, 80), (70, 96), (80, 106), (72, 122), (112, 116)]), "#5b6078", "#3a3d58", hi="#a9a6b4")
    c.fill(poly([(14, 99), (36, 97), (37, 103), (16, 105)]), WHITE)
    c.fill(poly([(114, 99), (92, 97), (91, 103), (112, 105)]), WHITE)
    with c.at(64, 56, 90, 1.02):
        fist(c, "#b8b2c8", GOLD, "#fff0a8")
    rock(c, 17, 66, 9, rot=15)
    rock(c, 112, 64, 10, rot=-20)


def _chevron(c: Canvas, x: float, y: float, rot: float, s: float = 1.0, col: str = WHITE) -> None:
    with c.at(x, y, rot, s):
        c.shape(poly([(-7, -10), (2, -10), (11, 0), (2, 10), (-7, 10), (2, 0)]), col, w=3.0, d=(0, 0))


def ult_speedline(c: Canvas) -> None:
    blast(c, BLUE, DBLUE, YELLOW, "#ffb01e")
    with c.at(64, 64, -9):
        c.shape(rr(-32, -43, 64, 86, 2), PAPER, "#e0cba0", w=3.6)
        c.shape(rr(-26, -37, 52, 27, 1), "#dff3fc", "#b8e1f5", w=2.4, d=(0, 0))
        c.shape(rr(-26, -5, 24, 42, 1), "#fff6db", "#f0dfad", w=2.4, d=(0, 0))
        c.shape(rr(2, -5, 24, 42, 1), "#dff3fc", "#b8e1f5", w=2.4, d=(0, 0))
    zig = poly([(14, 100), (96, 80), (30, 48), (98, 25)], False)
    c.line(zig, INK, 21)
    c.line(zig, CYAN, 14)
    c.line(zig, YELLOW, 7.2)
    c.line(zig, WHITE, 2.8)
    with c.at(100, 24, -19):
        c.shape(poly([(-8, -16), (22, 0), (-8, 16), (-1, 0)]), CYAN, "#1483b5", hi="#c4f7ff", w=3.6, d=(2, 2))
        c.fill(poly([(-2, -7), (14, 0), (-2, 7), (2, 0)]), YELLOW)
        c.fill(poly([(1, -3), (10, 0), (1, 3)]), WHITE)
    _chevron(c, 55, 90, -14, 0.92, WHITE)
    _chevron(c, 66, 36, -19, 0.92, WHITE)
    c.shape(star(63, 64, 8, 21, 11.5, 12), YELLOW, "#f59a1b", w=3.2, d=(1.6, 1.6))
    c.fill(star(63, 64, 8, 11.5, 6, 12), WHITE)
    spark(c, 104, 82, 10, WHITE)
    spark(c, 22, 45, 10, WHITE)


def civilian(c: Canvas) -> None:
    with c.at(98, 52, 14):  # waving arm
        c.shape(rr(-9, -10, 20, 52, 8), TAN)
        c.shape(smooth([(-10, -8), (-15, -24), (-8, -28), (-3, -36), (4, -36), (9, -32), (15, -24), (13, -8)]), SKIN)
        for x in (-2, 5):
            c.line(poly([(x, -33), (x + 0.5, -23)], False), INK, 2.4)
    speed(c, [(75, 16, 80, 25), (118, 6, 115, 9)], 4)
    with c.at(54, 70, -4, 1.14):
        person(c, WOOD, TAN)


def star_full(c: Canvas) -> None:
    c.shape(star(64, 68, 5, 58, 27), YELLOW, "#f59a1b", hi="#fff3b0", w=4, d=(5, 5))


def star_empty(c: Canvas) -> None:
    c.shape(star(64, 68, 5, 58, 27), "#3b3a55", "#2a2940", w=4, d=(5, 5))
    c.line(star(64, 68, 5, 40, 18.6), "#64637f", 3)


DRAW: dict[str, Callable[[Canvas], None]] = {n: f for n, f in globals().items() if n in ICONS and callable(f)}
DRAW |= {"bolt": bolt_icon, "coin": coin_icon, "plate_c": plate(CYAN, "#1483b5", "#b5f0ff"), "plate_m": plate(MAGENTA, "#a81a63", "#ffb3d2"),
         "plate_y": plate(YELLOW, "#f0a01e", "#fff6c4"), "plate_k": plate("#34314f", INK, "#8f8bb5")}

RIM_INK, RIM_WHITE = 1.0, 2.8


def render(name: str) -> Canvas:
    """Draw once to find the extents, then again scaled so the art plus its sticker rim fills the cell and is never cut."""
    probe = Canvas(192, 192, 4)
    with probe.at(32, 32):
        DRAW[name](probe)
    ys, xs = np.nonzero(probe.pixels()[..., 3] > 0.5)
    x0, x1, y0, y1 = xs.min() / 4 - 32, (xs.max() + 1) / 4 - 32, ys.min() / 4 - 32, (ys.max() + 1) / 4 - 32
    s = (128 - 2 * (RIM_INK + RIM_WHITE + 1.7)) / max(x1 - x0, y1 - y0)
    cv = Canvas(128, 128, 12)
    with cv.at(64 - s * (x0 + x1) / 2, 64 - s * (y0 + y1) / 2, 0, s):
        DRAW[name](cv)
    return cv


if __name__ == "__main__":
    for name in sys.argv[1:] or ICONS:
        sticker(render(name), RIM_INK, RIM_WHITE, ICON_SCALE).save(ICONS_DIR / f"{name}.png")
