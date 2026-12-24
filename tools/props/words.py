"""python3 words.py [names...]   hand-lettered sound effects, assets/words/*.png (on a 512 x 320 grid, saved at twice that)."""
from __future__ import annotations

import math
import random
import sys
from collections.abc import Callable
from dataclasses import dataclass, field

import cairo
import numpy as np
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

from contract import FONT, WORD_SCALE, WORDS, WORDS_DIR
from ink2d import Canvas, Path, ell, mix, poly, smooth, star, sticker
from palette import *

W, H = 512, 320
Contour = np.ndarray  # n x 2
Warp = Callable[[np.ndarray, np.ndarray], tuple[np.ndarray, np.ndarray]]
_font = TTFont(FONT)
_glyphs, _cmap = _font.getGlyphSet(), _font.getBestCmap()


def glyph(ch: str) -> tuple[list[Contour], float]:
    """Flattened outline in font units, y up, with points dense enough to survive a warp."""
    pen = DecomposingRecordingPen(_glyphs)
    g = _glyphs[_cmap[ord(ch)]]
    g.draw(pen)
    out: list[Contour] = []
    pts: list[tuple[float, float]] = []

    def seg(f: Callable[[float], tuple[float, float]], length: float) -> None:
        n = max(2, int(length / 14))
        pts.extend(f(i / n) for i in range(1, n + 1))

    for op, a in pen.value:
        if op == "moveTo":
            pts = [a[0]]
        elif op == "lineTo":
            p, q = pts[-1], a[0]
            seg(lambda t, p=p, q=q: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), math.dist(p, q))
        elif op == "qCurveTo":
            ctrl = list(a[:-1])
            for i, c in enumerate(ctrl):
                e = a[-1] if i == len(ctrl) - 1 else ((c[0] + ctrl[i + 1][0]) / 2, (c[1] + ctrl[i + 1][1]) / 2)
                p = pts[-1]
                seg(lambda t, p=p, c=c, e=e: tuple((1 - t) ** 2 * p[k] + 2 * t * (1 - t) * c[k] + t * t * e[k] for k in (0, 1)), math.dist(p, c) + math.dist(c, e))
        elif op == "curveTo":
            p, (c, d, e) = pts[-1], a
            seg(lambda t, p=p, c=c, d=d, e=e: tuple((1 - t) ** 3 * p[k] + 3 * t * (1 - t) ** 2 * c[k] + 3 * t * t * (1 - t) * d[k] + t**3 * e[k] for k in (0, 1)),
                math.dist(p, c) + math.dist(c, d) + math.dist(d, e))
        elif op in ("closePath", "endPath"):
            p, q = pts[-1], pts[0]
            if math.dist(p, q) > 1:
                seg(lambda t, p=p, q=q: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), math.dist(p, q))
            out.append(np.array(pts, float))
    return out, float(g.width)


@dataclass
class Style:
    text: str
    fill: str
    low: str  # lower band of the letters
    shadow: str
    burst: str
    burst2: str
    warp: Warp
    box: tuple[float, float, float, float] = (52, 62, 460, 254)  # where the letters land
    letters: list[tuple[float, float, float]] = field(default_factory=lambda: [(0.0, 0.0, 1.0)])  # rotation, lift, scale, cycled
    track: float = -0.02
    back: Callable[[Canvas], None] | None = None
    front: Callable[[Canvas], None] | None = None
    shift: tuple[float, float] = (9, 10)
    dots: str | None = None
    tilt: float = 0
    split: float = 0.56


def layout(st: Style) -> list[list[Contour]]:
    """Per-letter jiggle, then the word's envelope warp in a unit square, then onto the canvas."""
    x = 0.0
    word: list[list[Contour]] = []
    for i, ch in enumerate(st.text):
        cs, adv = glyph(ch)
        rot, lift, sc = st.letters[i % len(st.letters)]
        allp = np.concatenate(cs)
        c0 = (allp.min(0) + allp.max(0)) / 2
        a = math.radians(rot)
        r = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]) * sc
        cs = [(c - c0) @ r.T + c0 + (x + adv * (sc - 1) / 2, lift * 700) for c in cs]
        word.append(cs)
        x += adv * sc * (1 + st.track)
    allp = np.concatenate([c for cs in word for c in cs])
    lo, hi = allp.min(0), allp.max(0)
    x0, y0, x1, y1 = st.box
    out = []
    for cs in word:
        new = []
        for c in cs:
            u, v = (c[:, 0] - lo[0]) / (hi[0] - lo[0]), 1 - (c[:, 1] - lo[1]) / (hi[1] - lo[1])
            u, v = st.warp(u, v)
            new.append(np.stack([x0 + u * (x1 - x0), y0 + v * (y1 - y0)], 1))
        out.append(new)
    return out


def path_of(cs: list[Contour]) -> Path:
    return [cmd for c in cs for cmd in poly([(float(x), float(y)) for x, y in c])]


# -- warps on the unit square (v grows downwards) --------------------------------
def envelope(top: Callable[[np.ndarray], np.ndarray], bot: Callable[[np.ndarray], np.ndarray], skew: float = 0, squeeze: float = 0) -> Warp:
    def f(u: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        uu = u + squeeze * np.sin(2 * math.pi * u) / (2 * math.pi)
        t, b = top(u), bot(u)
        vv = t + (b - t) * v
        return uu - skew * (vv - 0.5), vv

    return f


def hump(k: float) -> Callable[[np.ndarray], np.ndarray]:
    return lambda u: k * np.sin(math.pi * np.clip(u, 0, 1))


# -- bursts -----------------------------------------------------------------------
def spikes(n: int, seed: int, rx: float = 246, ry: float = 152, inner: float = 0.72, wild: float = 0.12, cx: float = 256, cy: float = 160) -> Path:
    rng = random.Random(seed)
    pts = []
    for i in range(2 * n):
        a = math.pi * (i + rng.uniform(-0.22, 0.22)) / n
        k = (1 - rng.uniform(0, wild)) if i % 2 == 0 else inner * (1 + rng.uniform(-wild, wild) * 0.6)
        c, s = math.cos(a), math.sin(a)
        sq = (abs(c) ** 2.6 + abs(s) ** 2.6) ** (-1 / 2.6)  # superellipse fills the wide cell better than an ellipse
        pts.append((cx + rx * k * c * sq, cy + ry * k * s * sq))
    return poly(pts)


def goo(seed: int, rx: float = 226, ry: float = 136) -> Path:
    rng = random.Random(seed)
    n = 15
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + rng.uniform(-0.2, 0.2)) / n
        k = rng.uniform(0.9, 1.08)
        for da, q in ((-0.10, 0.74), (-0.07, k * 0.95), (0, k * 1.04), (0.07, k * 0.95), (0.10, 0.74)):
            pts.append((256 + rx * q * math.cos(a + da), 160 + ry * q * math.sin(a + da)))
    return smooth(pts, k=0.85)


def scale_path(p: Path, k: float, cx: float = 256, cy: float = 160) -> Path:
    return [(c, tuple((v - (cx if i % 2 == 0 else cy)) * k + (cx if i % 2 == 0 else cy) for i, v in enumerate(a))) for c, a in p]


def two_bursts(st: Style, outer: Path, k: float = 0.86, dot: str | None = None) -> Callable[[Canvas], None]:
    def f(c: Canvas) -> None:
        c.shape(outer, st.burst2, st.burst2, w=7)
        inner = scale_path(outer, k)
        c.fill(inner, st.burst)
        c.dots(inner, dot or mix(st.burst, st.burst2, 0.75), 11, 0.4, 4.6, 45, 90)

    return f


def fracture(c: Canvas) -> None:
    """One jagged break running through the whole word, with a few splinters, drawn only inside the letters."""
    main = [(30, 176), (78, 150), (104, 186), (160, 146), (196, 188), (246, 150), (276, 184), (326, 144), (366, 186), (420, 148), (470, 178)]
    splits = [[(104, 186), (96, 214), (110, 232)], [(160, 146), (150, 118), (166, 96)], [(246, 150), (258, 120), (244, 100)], [(276, 184), (270, 212), (284, 236)],
              [(366, 186), (376, 212), (362, 232)], [(326, 144), (336, 116), (324, 96)]]
    for cs in layout(STYLES["krak"]):
        with c.clip(path_of(cs)):
            for line, w in ((main, 8.5), *((s, 4.5) for s in splits)):
                c.line(poly(line, False), INK, w)


def draw(name: str) -> Canvas:
    st = STYLES[name]
    c = Canvas(W, H, 6)
    if st.back:
        st.back(c)
    c.c.translate(W / 2, H / 2)
    c.c.rotate(math.radians(st.tilt))
    c.c.translate(-W / 2, -H / 2)
    letters = layout(st)
    paths = [path_of(cs) for cs in letters]
    dx, dy = st.shift
    steps = 10
    for grow, col in ((17, INK), (3.5, st.shadow)):  # extruded block shadow inside its own ink line
        for i in range(steps, -1, -1):
            with c.at(dx * i / steps, dy * i / steps):
                for p in paths:
                    if grow < 10:
                        c.fill(p, col)
                    c.line(p, col, grow)
    for p in paths:
        c.line(p, INK, 14)
    for cs, p in zip(letters, paths, strict=True):
        c.line(p, INK, 9)
        c.fill(p, st.fill)
        allp = np.concatenate(cs)
        y0, y1 = allp[:, 1].min(), allp[:, 1].max()
        x0, x1 = allp[:, 0].min(), allp[:, 0].max()
        with c.clip(p):
            ym = y0 + (y1 - y0) * st.split
            c.fill(smooth([(x0 - 20, ym + 8), ((x0 + x1) / 2, ym - 7), (x1 + 20, ym + 4), (x1 + 20, y1 + 30), (x0 - 20, y1 + 30)], k=0.6), st.low)
            if st.dots:
                c.dots(poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), st.dots, 9, 0, 3.6, 45, 90)
            # hard white glint: the letter minus itself nudged down-right
            c.c.push_group()
            c.fill(p, WHITE)
            c.c.set_operator(cairo.OPERATOR_DEST_OUT)
            with c.at(4.5, 5.5):
                c.fill(p, "#000000")
            c.c.pop_group_to_source()
            c.c.paint()
        c.line(p, INK, 4.5)
    if st.front:
        st.front(c)
    return c


# -- extras -----------------------------------------------------------------------
def lines_out(c: Canvas, items: list[tuple[float, float, float, float]], w: float = 7) -> None:
    for x0, y0, x1, y1 in items:
        c.line(poly([(x0, y0), (x1, y1)], False), INK, w)


def rings(c: Canvas) -> None:
    for k, col in ((1.0, "#4a2f8a"), (0.86, ORANGE_D), (0.72, "#ffb63d")):
        c.shape(spikes(26, 4, 246 * k, 152 * k, 0.9, 0.05), col, col, w=6)
    c.dots(spikes(26, 4, 246 * 0.72, 152 * 0.72, 0.9, 0.05), "#fff0b0", 12, 4.6, 0.5, 45, 90)


def sweep(c: Canvas) -> None:
    """Wind-blown burst: spikes on the right, long streaks trailing left."""
    rng = random.Random(8)
    pts = [(490, 128)]
    for i in range(7):
        y = 150 + i * 22
        pts += [(452 - i * 14 + (i % 2) * 20, y), (486 - i * 20, y + 16)]
    pts += [(330, 292)]
    for i in range(8):
        y = 296 - i * 33
        pts += [(16 + rng.uniform(0, 46), y - 4), (110 + rng.uniform(0, 46), y - 19)]
    pts += [(180, 34), (250, 12), (285, 36), (350, 14), (372, 40), (446, 26), (440, 66), (494, 72), (466, 104)]
    p = poly(pts)
    c.shape(p, BLUE, BLUE, w=7)
    q = scale_path(p, 0.85, 280, 160)
    c.fill(q, CYAN)
    c.dots(q, "#a9ecff", 11, 4.4, 0.5, 45, 0)


def cloud(c: Canvas) -> None:
    c.shape(spikes(17, 21, 246, 149, 0.74, 0.1), RED, RED, w=7)
    pts = []
    n = 13
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((256 + 196 * math.cos(a), 160 + 103 * math.sin(a)))
    for pw, col in ((7, INK), (0, "#ff9a2b")):
        for x, y in pts:
            c.fill(ell(x, y, 42 + pw / 2 * 1.6), col)
    c.fill(ell(256, 162, 200, 116), "#ff9a2b")
    c.dots(ell(256, 162, 214, 134), YELLOW, 12, 5.4, 0.6, 45, 90)


def teeth(c: Canvas) -> None:
    c.shape(spikes(15, 33, 248, 154, 0.8, 0.06), "#8f1838", "#8f1838", w=7)
    c.dots(spikes(15, 33, 220, 132, 0.8, 0.06), "#d9365e", 11, 1, 4.4)
    n = 9
    for sg in (-1, 1):  # upper and lower jaw, curved like a grin
        jaw = [(56 + 400 * k / 24, 160 + sg * (72 + 62 * math.sin(math.pi * k / 24))) for k in range(25)]
        gum = [(x, y + sg * 16) for x, y in jaw]
        c.shape(poly(jaw + gum[::-1]), RED, w=6, d=(0, 0))
        for i in range(n):
            x0, x1 = 60 + i * 392 / n, 60 + (i + 1) * 392 / n
            y0, y1 = (160 + sg * (74 + 62 * math.sin(math.pi * (x - 56) / 400)) for x in (x0, x1))
            c.shape(poly([(x0, y0), (x1, y1), ((x0 + x1) / 2, (y0 + y1) / 2 - sg * 58)]), WHITE, "#d8d2e4", w=5)


def gooey(c: Canvas) -> None:
    g = goo(5)
    c.shape(g, "#5d9a1f", "#3f7517", w=7, d=(8, 9))
    c.fill(scale_path(g, 0.84), "#b9e84a")
    c.dots(scale_path(g, 0.84), "#8fd02c", 12, 0.6, 5, 45, 90)
    for x, y, r in ((30, 40, 13), (482, 58, 11), (470, 288, 14), (44, 292, 9), (250, 20, 8)):
        c.shape(ell(x, y, r), "#9ccc3c", "#5d9a1f", w=6, d=(3, 3))
    for x, h, w in ((118, 62, 13), (216, 44, 10), (322, 66, 13), (398, 46, 10)):  # slime running out from under the letters
        p = smooth([(x - w * 1.6, 200), (x - w * 0.75, 226 + h * 0.4), (x - w, 226 + h * 0.8), (x, 226 + h), (x + w, 226 + h * 0.8), (x + w * 0.75, 226 + h * 0.4), (x + w * 1.6, 200)], k=0.9)
        c.shape(p, "#d6f58a", "#8fd02c", w=5.5, d=(4, 4))


def zap_front(c: Canvas) -> None:
    for x, y, r, s in ((40, 74, -28, 1.0), (474, 246, 150, 1.0)):
        with c.at(x, y, r, s):
            c.shape(poly([(8, -46), (-24, 6), (-5, 6), (-14, 46), (25, -10), (5, -10), (22, -46)]), WHITE, "#a9ecff", w=6)


def rescue_back(c: Canvas) -> None:
    c.shape(spikes(24, 14, 248, 153, 0.86, 0.03), BLUE, BLUE, w=7)
    q = spikes(24, 14, 218, 130, 0.86, 0.03)
    with c.clip(q):
        c.fill(q, "#ffe27a")
        for i in range(0, 32, 2):
            a, b = math.pi * i / 16, math.pi * (i + 1) / 16
            c.fill(poly([(256, 186), (256 + 400 * math.cos(a), 186 + 400 * math.sin(a)), (256 + 400 * math.cos(b), 186 + 400 * math.sin(b))]), "#fff6cf")


def rescue_front(c: Canvas) -> None:
    for x, y, r, rot in ((256, 44, 30, 0), (188, 54, 19, -14), (324, 54, 19, 14)):
        c.shape(star(x, y, 5, r, r * 0.45, rot), YELLOW, "#f59a1b", w=6, d=(3, 3))


ORANGE_D = "#f0702a"
STYLES: dict[str, Style] = {
    "pow": Style("POW!", RED, "#b81d3c", YELLOW, "#fff3b0", YELLOW, envelope(lambda u: 0.12 - 0.2 * np.sin(math.pi * u), lambda u: 0.9 + 0.16 * np.sin(math.pi * u)),
                 box=(66, 74, 446, 246), letters=[(6, 0, 1), (-3, 0.02, 1.08), (-7, 0, 1), (-10, 0.03, 1)], tilt=-6),
    "bam": Style("BAM!", YELLOW, "#ff9a1e", RED, "#7fdcf7", BLUE, envelope(lambda u: 0.34 - 0.44 * u, lambda u: 0.84 + 0.2 * u, 0.06, 0.25), box=(58, 70, 452, 246),
                 letters=[(4, 0, 1), (-2, 0, 1), (-5, 0, 1), (-9, 0, 1)], tilt=-4),
    "zap": Style("ZAP!", CYAN, "#1a74d0", YELLOW, YELLOW, "#7a35c9", envelope(lambda u: 0.18 * np.abs((u * 3) % 1 - 0.5) * 2 - 0.05, lambda u: 0.86 + 0.2 * np.abs((u * 3) % 1 - 0.5) * 2, 0.2),
                 box=(78, 66, 436, 246), letters=[(9, -0.04, 1), (-8, 0.08, 1.02), (7, -0.05, 1), (-12, 0.05, 1)], front=zap_front, tilt=-3),
    "krak": Style("KRAK!", WHITE, "#ffd36e", ORANGE_D, "#ffb63d", "#3a2f66", envelope(lambda u: 0.02 + 0.1 * u, lambda u: 0.98 - 0.1 * u, -0.05), box=(54, 72, 458, 242),
                  letters=[(-5, 0.03, 1), (6, -0.03, 1), (-6, 0.03, 1), (5, -0.03, 1), (-8, 0.02, 1)], front=fracture, tilt=3),
    "wham": Style("WHAM!", MAGENTA, "#a81a63", "#ffe27a", "#c9f5ff", CYAN, envelope(lambda u: 0.26 * (2 * u - 1) ** 2 - 0.02, lambda u: 1.04 - 0.16 * (2 * u - 1) ** 2, 0.04), box=(48, 76, 464, 244),
                  letters=[(7, 0, 1), (3, 0, 1), (0, 0, 1), (-4, 0, 1), (-9, 0, 1)], tilt=4),
    "thoom": Style("THOOM", "#ffe27a", ORANGE_D, "#4a2f8a", ORANGE_D, "#4a2f8a", envelope(lambda u: 0.24 - 0.34 * np.exp(-((u - 0.52) / 0.24) ** 2), lambda u: 0.84 + 0.24 * np.exp(-((u - 0.52) / 0.24) ** 2)),
                   box=(50, 74, 462, 246), back=rings, tilt=0, shift=(0, 15)),
    "biff": Style("BIFF!", "#8fe04a", "#3f9a3a", BLUE, "#ffd2e4", MAGENTA, envelope(lambda u: 0.0 * u, lambda u: 1 + 0.0 * u, 0.1), box=(78, 74, 434, 244),
                  letters=[(10, 0.0, 1.05), (-8, 0.12, 0.9), (7, -0.04, 1.0), (-10, 0.08, 1.05), (12, 0.02, 1)], track=0.03, tilt=-5),
    "splat": Style("SPLAT!", "#d6f58a", "#8fd02c", "#3a2f66", "#b9e84a", "#5d9a1f", envelope(lambda u: 0.1 + 0.07 * np.sin(u * 9), lambda u: 0.88 + 0.08 * np.sin(u * 11 + 1)), box=(62, 78, 450, 234),
                   letters=[(6, 0, 1), (-4, 0.04, 1), (3, -0.02, 1), (-5, 0.03, 1.04), (5, 0, 1), (-10, 0.04, 1)], back=gooey),
    "fwoosh": Style("FWOOSH!", WHITE, "#8fe6ff", BLUE, CYAN, BLUE, envelope(lambda u: 0.38 - 0.42 * u**1.4, lambda u: 0.78 + 0.26 * u**1.4, 0.24, 0.3), box=(66, 72, 446, 244), back=sweep, tilt=-5, shift=(-13, 6)),
    "crunch": Style("CRUNCH!", "#ffcf3a", "#f0702a", "#5a1030", WHITE, "#8f1838", envelope(lambda u: 0.02 + 0.2 * np.sin(math.pi * u), lambda u: 0.98 - 0.2 * np.sin(math.pi * u)), box=(46, 80, 466, 240),
                    letters=[(4, 0, 1), (-4, 0, 1), (3, 0, 1), (-3, 0, 1), (4, 0, 1), (-4, 0, 1), (-6, 0, 1)], back=teeth),
    "kaboom": Style("KABOOM!", YELLOW, "#ff8a1e", "#8f1838", "#ff9a2b", RED, envelope(lambda u: 0.14 - 0.24 * np.sin(math.pi * u), lambda u: 0.86 + 0.2 * np.sin(math.pi * u), 0, -0.25), box=(36, 72, 476, 246),
                    letters=[(8, 0, 1), (5, 0, 1), (2, 0, 1), (-1, 0, 1), (-3, 0, 1), (-6, 0, 1), (-10, 0, 1)], back=cloud),
    "rescued": Style("RESCUED!", WHITE, "#bfe4ff", RED, YELLOW, BLUE, envelope(lambda u: 0.22 - 0.26 * np.sin(math.pi * u), lambda u: 0.98 - 0.22 * np.sin(math.pi * u)), box=(50, 92, 462, 252),
                     back=rescue_back, front=rescue_front),
}
STYLES["pow"].back = two_bursts(STYLES["pow"], spikes(15, 2, inner=0.66), 0.84, "#ffb63d")
STYLES["bam"].back = two_bursts(STYLES["bam"], spikes(12, 5, inner=0.7, wild=0.16), 0.86, WHITE)
STYLES["zap"].back = two_bursts(STYLES["zap"], spikes(9, 12, inner=0.56, wild=0.1), 0.84, "#fff3b0")
STYLES["krak"].back = two_bursts(STYLES["krak"], spikes(11, 31, inner=0.64, wild=0.16), 0.84, "#ffe27a")
STYLES["wham"].back = two_bursts(STYLES["wham"], spikes(20, 9, inner=0.76, wild=0.08), 0.85, "#7fdcf7")
STYLES["biff"].back = two_bursts(STYLES["biff"], spikes(13, 17, inner=0.74, wild=0.14), 0.86, "#ff9cc4")

if __name__ == "__main__":
    for name in sys.argv[1:] or WORDS:
        sticker(draw(name), 0, 4, WORD_SCALE).save(WORDS_DIR / f"{name}.png")
