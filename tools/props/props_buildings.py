"""Six buildings, 12 x 10 m. Fronts face +Z; roofs carry the silhouette because the camera looks down on them."""
from __future__ import annotations

import math
from collections.abc import Iterator, Sequence
from contextlib import contextmanager

from kit import V2, V3, Model, star
from palette import *

W, D = 12.0, 10.0
SHUT = "#e9dcc0"


@contextmanager
def wall(m: Model, side: str, w: float = W, d: float = D) -> Iterator[float]:
    """Enter a wall's own frame: X along the wall, Z = 0 on its surface. Yields the wall's length."""
    ry, off, length = {"f": (0, d / 2, w), "r": (90, w / 2, d), "k": (180, d / 2, w), "l": (-90, w / 2, d)}[side]
    with m.at(ry=ry), m.at(z=off):
        yield length


def spread(length: float, n: int, margin: float) -> list[float]:
    return [0.0] if n == 1 else [-length / 2 + margin + (length - 2 * margin) * i / (n - 1) for i in range(n)]


def window(m: Model, x: float, y: float, w: float, h: float, trim: str, kind: int = 0, sill: str | None = None, hood: str | None = None,
           rich: bool = True) -> None:
    """kind: 0 dark, 1 lit, 2 half blind. Panes are flat, sill and hood stand proud so they catch ink and shadow."""
    m.rect(x, y - 0.12, 0.05, w + 0.3, h + 0.24, trim)
    m.rect(x, y, 0.1, w, h, LIT if kind == 1 else GLASS, glow=kind == 1)
    if kind == 2:
        m.rect(x, y + h * 0.5, 0.14, w, h * 0.5, SHUT)
    if rich:
        m.rect(x, y + h * 0.47, 0.18, w, 0.1, trim)
        if kind == 0:
            m.quad([(x - w * 0.3, y + 0.08, 0.14), (x - w * 0.05, y + 0.08, 0.14), (x + w * 0.38, y + h - 0.08, 0.14), (x + w * 0.13, y + h - 0.08, 0.14)],
                   (0, 0, 1), GLINT)
    m.box(x, y - 0.24, 0.14, w + 0.5, 0.18, 0.36, sill or trim, hide="k")
    if hood:
        m.box(x, y + h + 0.08, 0.1, w + 0.44, 0.26, 0.28, hood, hide="kb")


def grid(m: Model, xs: Sequence[float], ys: Sequence[float], w: float, h: float, trim: str, seed: int, hood: str | None = None,
         rich: bool = True, skip: Sequence[tuple[int, int]] = ()) -> None:
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            if (i, j) not in skip:
                window(m, x, y, w, h, trim, (0, 0, 1, 0, 2, 0, 0, 2, 1, 0, 0)[(i * 3 + j * 5 + seed) % 11], hood=hood, rich=rich)


def roof(m: Model, w: float, d: float, y: float, deck: str, side: str, cope: str, h: float = 0.7, t: float = 0.36, over: float = 0.12) -> None:
    m.quad([(-w / 2, y, -d / 2), (w / 2, y, -d / 2), (w / 2, y, d / 2), (-w / 2, y, d / 2)], (0, 1, 0), deck)
    for sz in (-1, 1):
        m.box(0, y, sz * (d / 2 - t / 2), w, h, t, side, hide="bt")
        m.box(0, y + h, sz * (d / 2 - t / 2), w + 2 * over, 0.2, t + 2 * over, cope)
    for sx in (-1, 1):
        m.box(sx * (w / 2 - t / 2), y, 0, t, h, d - 2 * t, side, hide="btfk")
        m.box(sx * (w / 2 - t / 2), y + h, 0, t + 2 * over, 0.2, d - 2 * t, cope, hide="fk")


def ac(m: Model, x: float, y: float, z: float, s: float = 1.0, c: str = CHROME) -> None:
    with m.at(x, y, z, s=s):
        m.box(0, 0.12, 0, 1.7, 1.0, 1.3, c, 0.06, hide="b")
        m.box(0, 0, 0, 1.5, 0.14, 1.1, DARK, hide="bt")
        m.lathe(0, 1.1, 0, [(0.52, 0), (0.52, 0.14)], STEEL, 10, hide="b")
        m.disc(0, 1.245, 0, 0.42, DARK, 10, facing=(0, 1, 0))
        for i in range(4):
            with m.at(0, 1.26, 0, ry=i * 90 + 20):
                m.quad([(0, 0, 0), (0.12, 0, 0.38), (-0.12, 0, 0.38)], (0, 1, 0), WHITE)


def vent(m: Model, x: float, y: float, z: float, h: float = 1.1, c: str = STEEL) -> None:
    m.lathe(x, y, z, [(0.2, 0), (0.2, h), (0.42, h + 0.05), (0.1, h + 0.35), (0, h + 0.36)], [c, DARK, CHROME, CHROME], 8, hide="b")


def hatch(m: Model, x: float, y: float, z: float, wallc: str, top: str, door: str) -> None:
    """Stair bulkhead with a lit door towards the viewer."""
    m.box(x, y, z, 2.3, 2.2, 2.2, wallc, hide="b")
    m.box(x, y + 2.2, z, 2.6, 0.22, 2.5, top)
    with m.at(z=z + 1.1):
        m.rect(x, y, 0.05, 1.2, 1.8, top)
        m.rect(x, y, 0.09, 0.95, 1.68, door)


def skylight(m: Model, x: float, y: float, z: float, w: float, d: float, frame: str, glow: bool = True) -> None:
    m.box(x, y, z, w, 0.35, d, frame, hide="b")
    n = 3
    for i in range(n):
        xx = x - w / 2 + w * (i + 0.5) / n
        ww = w / n - 0.14
        for s in (-1, 1):
            m.quad([(xx - ww / 2, y + 0.38, z + s * d * 0.46), (xx + ww / 2, y + 0.38, z + s * d * 0.46), (xx + ww / 2, y + 0.98, z), (xx - ww / 2, y + 0.98, z)],
                   (0, 1, s), LIT if glow else "#7fc8ea", glow=glow)
    pts: list[V2] = [(-d / 2, 0), (d / 2, 0), (0, 0.66)]
    with m.at(x, y + 0.32, z, ry=90):
        m.prism(pts, -w / 2, w / 2, frame)


def awning(m: Model, x: float, y: float, w: float, drop: float, out: float, n: int, c1: str, c2: str) -> None:
    for i in range(n):
        ww = w / n
        xx = x - w / 2 + ww * (i + 0.5)
        c = c1 if i % 2 == 0 else c2
        m.solid([(xx + sx * ww / 2, yy, zz) for yy, zz in ((y, 0), (y - 0.1, 0), (y - drop, out), (y - drop - 0.35, out)) for sx in (-1, 1)],
                [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)], c, drop=lambda v: abs(v.x) > 0.9)


def clothesline(m: Model, x0: float, x1: float, y: float, z: float) -> None:
    for x in (x0, x1):
        m.box(x, y, z, 0.14, 2.0, 0.14, WOOD, hide="b")
        m.box(x, y + 1.8, z, 0.14, 0.12, 0.9, WOOD)
    n = 4
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.7) / (n + 0.4)
        c = (WHITE, RED, CYAN, YELLOW)[i]
        w, h = (1.0, 0.8, 0.7, 0.9)[i] * 0.9, (1.2, 0.8, 1.1, 0.7)[i]
        m.box(x, y + 1.84 - h, z + (0.2 if i % 2 else -0.1), w, h, 0.07, c)
    m.box((x0 + x1) / 2, y + 1.84, z + 0.04, x1 - x0, 0.05, 0.05, INK)


# -- the buildings ----------------------------------------------------------------
def building_a(m: Model) -> None:
    """Brownstone: stoop, two-storey bay, bracketed cornice, roof garden and washing."""
    body, dark, trim, corn = "#b45a3c", "#8a3f30", "#f0c48a", "#6d2f38"
    H = 13.6
    m.box(0, 0, 0, W, H, D, body, hide="bt")
    m.box(0, 0, 0, W + 0.3, 1.1, D + 0.3, dark, hide="b")
    with wall(m, "f"):
        xs = [-4.3, -1.75, 0.95, 3.6]
        grid(m, xs[2:], [2.3, 5.3, 8.2, 11.0], 1.35, 1.85, trim, 1, hood=trim, skip=[(0, 0)])
        grid(m, xs[:2], [11.0], 1.35, 1.85, trim, 4, hood=trim)
        for y in (4.65, 10.35):
            m.box(0, y, 0.08, W + 0.1, 0.22, 0.24, trim, hide="kb")
        # bay window
        with m.at(-3.0, 1.1, 0):
            pts: list[V2] = [(-2.2, 0), (2.2, 0), (1.45, 1.25), (-1.45, 1.25)]
            with m.at(rx=90):
                m.prism([(x, y) for x, y in pts], -9.0, 0, body, hide="f")
                for y in (0.0, 3.0, 6.0, 9.0):
                    m.prism([(x * 1.07, z * 1.12) for x, z in pts], -y - 0.3, -y, dark if y == 0 else trim)
            for j, y in enumerate((0.75, 3.75, 6.7)):
                with m.at(0, y, 1.25):
                    window(m, 0, 0, 1.8, 1.75, trim, (1, 0, 2)[j])
                for s in (-1, 1):
                    with m.at(s * 1.825, y, 0.625, ry=s * 59):
                        window(m, 0, 0, 0.7, 1.75, trim, (0, 1, 0)[j], rich=False)
            m.lathe(0, 9.0, 0.35, [(1.9, 0), (1.3, 0.5), (0, 0.75)], "#2f8f86", 8, squash=0.6, hide="b")
        # stoop and door under a hood
        for i in range(5):
            m.box(0.95, 0, 0.25 + (4 - i) * 0.19, 2.1, 0.28 * (i + 1), 0.38 + (4 - i) * 0.38, "#e2b98a" if i % 2 else "#d2a274", hide="bk")
        for s in (-1, 1):
            m.box(0.95 + s * 1.2, 0, 1.0, 0.36, 1.5, 2.1, dark, hide="bk")
            m.ball(0.95 + s * 1.2, 1.72, 1.8, 0.27, trim, 8, 5)
        m.box(0.95, 1.4, 0.12, 2.0, 3.0, 0.3, trim, hide="kb")
        m.rect(0.95, 1.4, 0.3, 1.45, 2.3, "#1f7a6d")
        m.rect(0.95, 3.75, 0.3, 1.45, 0.5, LIT, glow=True)
        m.rect(0.95, 2.45, 0.34, 0.9, 0.95, GLASS)
        m.box(0.95, 4.35, 0.35, 2.5, 0.3, 0.8, trim, 0.05, hide="k")
        for x, y in ((3.6, 5.3), (3.6, 2.3)):  # window boxes
            m.box(x, y - 0.42, 0.4, 1.8, 0.36, 0.45, "#1f7a6d", hide="k")
            for k in range(4):
                m.ball(x - 0.62 + k * 0.41, y + 0.02, 0.42, 0.24, (RED, YELLOW, RED, MAGENTA)[k], 6, 4)
        # cornice
        m.box(0, H - 0.45, 0.25, W + 0.5, 0.5, 0.6, corn, hide="k")
        m.box(0, H + 0.05, 0.42, W + 0.9, 0.4, 0.95, corn, 0.08, hide="k")
        for i in range(9):
            m.box(-5.4 + i * 1.35, H - 0.75, 0.42, 0.34, 0.8, 0.6, trim, hide="kt")
        m.prism([(-2.0, H + 0.45), (2.0, H + 0.45), (1.4, H + 1.35), (0.5, H + 1.75), (-0.5, H + 1.75), (-1.4, H + 1.35)], -0.2, 0.55, corn)
        m.disc(0, H + 1.05, 0.6, 0.45, trim, 10)
    for side in "rl":
        with wall(m, side) as ln:
            grid(m, spread(ln, 3, 2), [2.6, 5.4, 8.2, 11.0], 1.1, 1.6, trim, 3, rich=False)
    with wall(m, "k") as ln:
        grid(m, spread(ln, 4, 1.8), [2.6, 5.4, 8.2, 11.0], 1.1, 1.6, trim, 6, rich=False)
    roof(m, W, D, H, "#7d7f9b", body, trim)
    for x, z in ((-4.9, -2.8), (4.9, -2.8)):
        m.box(x, H, z, 1.2, 2.5, 2.2, body, hide="b")
        m.box(x, H + 2.5, z, 1.5, 0.3, 2.5, trim)
        for k in (-0.55, 0.55):
            m.lathe(x, H + 2.8, z + k, [(0.3, 0), (0.24, 0.6)], "#d9743f", 8, hide="b")
    m.box(-2.3, H, -2.6, 3.0, 0.4, 2.0, WOOD, hide="b")  # roof garden
    m.quad([(-3.65, H + 0.41, -3.45), (-0.95, H + 0.41, -3.45), (-0.95, H + 0.41, -1.75), (-3.65, H + 0.41, -1.75)], (0, 1, 0), BROWN)
    for i in range(6):
        m.blob(-3.25 + (i % 3) * 0.95, H + 0.62, -3.0 + (i // 3) * 0.85, 0.36, (LEAF_LIT, LEAF, LEAF_DARK), sub=1, seed=i)
        if i % 2 == 0:
            m.ball(-3.2 + (i % 3) * 0.95, H + 0.98, -2.9 + (i // 3) * 0.85, 0.14, RED, 6, 4)
    skylight(m, 2.3, H, -2.6, 2.8, 2.0, "#1f7a6d")
    clothesline(m, -4.3, 3.6, H, 1.6)
    vent(m, 4.7, H, 1.8)


def building_b(m: Model) -> None:
    """Art-deco tower: three setbacks, vertical piers, gold sunburst and crown."""
    body, pier, teal, gold = "#f1ddb0", "#fff3d2", "#1f8f94", GOLD
    tiers = [(W, D, 0.0, 9.0), (9.4, 7.8, 9.0, 18.5), (6.8, 5.8, 18.5, 24.6)]
    for t, (w, d, y0, y1) in enumerate(tiers):
        m.box(0, y0, 0, w, y1 - y0, d, body, hide="bt")
        for side in "frkl":
            with wall(m, side, w, d) as ln:
                front = side == "f"
                n = max(2, round(ln / 2.0))
                n += 1 - n % 2
                cell = (ln - 0.8) / n
                base = y0 + (0.5 if t else 5.0 if front else 1.4)
                for i in range(n):
                    x = -ln / 2 + 0.4 + cell * (i + 0.5)
                    h = y1 - base - 0.9
                    m.rect(x, base, 0.05, cell * 0.62, h, GLASS)
                    floors = round(h / 2.0)
                    for f in range(floors):
                        yy = base + h * f / floors
                        m.rect(x, yy, 0.1, cell * 0.62, 0.55, teal)
                        if (i * 5 + f * 3 + t + len(side)) % 7 == 0:
                            m.rect(x, yy + 0.55, 0.1, cell * 0.62, h / floors - 0.55, LIT, glow=True)
                        elif front and (i + f) % 2 == 0:
                            m.quad([(x - cell * 0.2, yy + 0.6, 0.1), (x, yy + 0.6, 0.1), (x + cell * 0.22, yy + h / floors - 0.05, 0.1), (x + cell * 0.02, yy + h / floors - 0.05, 0.1)],
                                   (0, 0, 1), GLINT)
                    if h > 2:  # chevron caps
                        m.prism([(x - cell * 0.31, base + h), (x + cell * 0.31, base + h), (x, base + h + 0.55)], 0, 0.16, gold, hide="k")
                for i in range(n + 1):
                    x = -ln / 2 + 0.4 + cell * i
                    tall = 0.55 if i in (0, n) else 0.25
                    m.box(x, base - 0.5, 0.17, cell * 0.24 + 0.1, y1 - base + 0.5 + tall, 0.34, pier, hide="kb")
        nw, nd = tiers[t + 1][:2] if t < 2 else (0.0, 0.0)
        if t < 2:
            m.quad([(-w / 2, y1, -d / 2), (w / 2, y1, -d / 2), (w / 2, y1, d / 2), (-w / 2, y1, d / 2)], (0, 1, 0), "#7cc4bd")
            for sz in (-1, 1):
                m.box(0, y1, sz * (d / 2 - 0.15), w + 0.2, 0.42, 0.42, gold)
            for sx in (-1, 1):
                m.box(sx * (w / 2 - 0.15), y1, 0, 0.42, 0.42, d - 0.4, gold)
                for sz in (-1, 1):  # corner fins
                    x, z = sx * (w / 2 - 0.55), sz * (d / 2 - 0.55)
                    m.box(x, y1, z, 0.95, 1.1, 0.95, pier, hide="b")
                    m.box(x, y1 + 1.1, z, 0.62, 0.8, 0.62, teal, hide="b")
                    m.lathe(x, y1 + 1.9, z, [(0.36, 0), (0, 1.0)], gold, 4, hide="b")
    with wall(m, "f"):
        # entrance with sunburst fan
        m.box(0, 0, 0.3, 5.4, 4.6, 0.8, teal, hide="kb")
        m.box(0, 4.5, 0.4, 5.9, 0.3, 1.1, gold, hide="k")
        for i in range(9):
            a0, a1 = math.pi * i / 9, math.pi * (i + 1) / 9
            m.quad([(0, 2.55, 0.76), (2.2 * math.cos(a0), 2.55 + 1.8 * math.sin(a0), 0.76), (2.2 * math.cos(a1), 2.55 + 1.8 * math.sin(a1), 0.76)], (0, 0, 1),
                   gold if i % 2 == 0 else WHITE)
        m.rect(0, 0, 0.75, 4.4, 2.5, gold)
        for x in (-1.45, 0, 1.45):
            m.rect(x, 0, 0.8, 1.2, 2.3, GLASS if x else LIT, glow=x == 0)
        for sx in (-1, 1):
            m.box(sx * 3.05, 0, 0.55, 0.5, 5.4, 0.9, pier, hide="kb")
            m.lathe(sx * 3.05, 5.4, 0.55, [(0.4, 0), (0, 0.8)], gold, 4, hide="b")
            for x in (4.4,):
                m.rect(sx * x, 0.9, 0.06, 1.7, 2.9, gold)
                m.rect(sx * x, 1.1, 0.1, 1.35, 2.5, GLASS)
                m.quad([(sx * x - 0.4, 1.2, 0.14), (sx * x, 1.2, 0.14), (sx * x + 0.45, 3.5, 0.14), (sx * x + 0.05, 3.5, 0.14)], (0, 0, 1), GLINT)
        m.box(0, 0, 0.08, W + 0.2, 0.7, 0.3, teal, hide="kb")
    # crown
    y = 24.6
    m.box(0, y, 0, 7.0, 0.35, 6.0, gold)
    m.box(0, y + 0.35, 0, 5.2, 0.9, 4.6, teal, hide="b")
    m.lathe(0, y + 1.25, 0, [(2.2, 0), (2.05, 0.55), (1.5, 1.3), (0.75, 1.85), (0.3, 2.1)], [LIT, gold, "#ffd766", gold], 8, squash=0.92, hide="b")
    for side in "frkl":
        with m.at(0, y + 0.35, 0, ry={"f": 0, "r": 90, "k": 180, "l": -90}[side]):
            m.prism([(-1.25, 0), (1.25, 0), (0.85, 1.3), (0.4, 1.9), (0, 2.1), (-0.4, 1.9), (-0.85, 1.3)], 1.9, 2.5, gold)
            m.prism([(-0.8, 0.15), (0.8, 0.15), (0.5, 1.15), (0, 1.6), (-0.5, 1.15)], 2.5, 2.56, LIT, glow=True, hide="k")
    m.lathe(0, y + 3.2, 0, [(0.35, 0), (0.12, 0.5), (0.05, 2.15)], gold, 6, hide="b")
    m.ball(0, y + 4.0, 0, 0.3, "#ff4a3a", 8, 5, glow=True)


def building_c(m: Model) -> None:
    """Brick walk-up: shopfront, zigzag fire escape, water tower."""
    brick, dark, trim, iron = "#cf4632", "#a02f2c", "#ffe9c4", "#2b3358"
    H = 16.4
    m.box(0, 0, 0, W, H, D, brick, hide="bt")
    ys = [5.1, 8.1, 11.1, 13.9]
    with wall(m, "f"):
        grid(m, [-4.5, -2.1], ys, 1.4, 1.75, trim, 2, hood=trim)
        grid(m, [1.55, 4.3], ys, 1.4, 1.75, trim, 5, hood=trim)
        for i in range(5):  # brick quoins
            for sx in (-1, 1):
                m.box(sx * 5.72, 4.6 + i * 2.35, 0.05, 0.6, 1.1, 0.2, dark, hide="k")
        # shopfront
        m.box(0, 0, 0.15, W + 0.1, 3.9, 0.4, "#1f7f63", hide="kb")
        m.box(0, 3.85, 0.25, W + 0.4, 0.4, 0.7, trim, hide="k")
        for x, w in ((-3.9, 3.0), (3.6, 3.6)):
            m.rect(x, 0.75, 0.38, w + 0.25, 2.2, trim)
            m.rect(x, 0.87, 0.42, w, 1.95, "#4d8fc0")
            m.quad([(x - w * 0.3, 0.95, 0.46), (x - w * 0.1, 0.95, 0.46), (x + w * 0.2, 2.7, 0.46), (x, 2.7, 0.46)], (0, 0, 1), GLINT)
        m.rect(-0.6, 0.1, 0.38, 1.7, 2.85, trim)
        m.rect(-0.6, 0.1, 0.42, 1.35, 2.6, dark)
        m.rect(-0.6, 1.2, 0.46, 0.95, 1.3, LIT, glow=True)
        with m.at(z=0.35):
            awning(m, -3.9, 3.75, 3.7, 0.75, 1.5, 7, YELLOW, WHITE)
            awning(m, 3.6, 3.75, 4.3, 0.75, 1.5, 8, CYAN, WHITE)
        for i, c in enumerate((RED, GOLD, "#7fcf4a")):  # crates of fruit
            m.box(2.3 + i * 1.15, 0, 1.1, 1.0, 0.6, 0.8, WOOD, hide="bk")
            for k in range(4):
                m.ball(2.05 + i * 1.15 + (k % 2) * 0.5, 0.66, 0.92 + (k // 2) * 0.38, 0.22, c, 6, 4)
        # fire escape
        x0, x1, dep = 0.6, 5.3, 1.25
        for j, y in enumerate((4.6, 7.6, 10.6, 13.4)):
            m.box((x0 + x1) / 2, y, 0.1 + dep / 2, x1 - x0, 0.14, dep, iron)
            m.box((x0 + x1) / 2, y + 1.0, 0.1 + dep, x1 - x0, 0.1, 0.1, iron)
            for s in (x0, x1):
                m.box(s, y + 1.0, 0.1 + dep / 2, 0.1, 0.1, dep, iron)
            for k in range(6):
                m.box(x0 + (x1 - x0) * k / 5, y, 0.1 + dep, 0.09, 1.05, 0.09, iron, hide="bt")
            if j < 3:  # stair to the next landing
                xa, xb = (x0 + 0.5, x1 - 0.7) if j % 2 == 0 else (x1 - 0.5, x0 + 0.7)
                ny = (7.6, 10.6, 13.4)[j]
                for zz in (0.45, 1.05):
                    m.solid([(xa, y + 0.1, zz), (xa + (0.28 if xb > xa else -0.28), y + 0.1, zz), (xb, ny + 0.1, zz), (xb - (0.28 if xb > xa else -0.28), ny + 0.1, zz),
                             (xa, y + 0.1, zz + 0.08), (xa + (0.28 if xb > xa else -0.28), y + 0.1, zz + 0.08), (xb, ny + 0.1, zz + 0.08), (xb - (0.28 if xb > xa else -0.28), ny + 0.1, zz + 0.08)],
                            [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], iron)
                for k in range(1, 7):
                    f = k / 7
                    m.box(xa + (xb - xa) * f, y + 0.1 + (ny - y) * f, 0.79, 0.3, 0.07, 0.6, "#5a68a0", hide="b")
        for x in (4.55, 4.95):  # drop ladder
            m.box(x, 2.6, 1.42, 0.08, 2.1, 0.08, iron, hide="b")
        for k in range(4):
            m.box(4.75, 2.8 + k * 0.45, 1.42, 0.4, 0.07, 0.07, iron)
        # corbelled top
        m.box(0, H - 0.5, 0.15, W + 0.3, 0.55, 0.45, dark, hide="k")
        for i in range(12):
            m.box(-5.5 + i, H - 0.95, 0.12, 0.45, 0.5, 0.3, trim, hide="kt")
    for side in "rl":
        with wall(m, side):
            grid(m, [-3.4, 3.4], ys, 1.15, 1.6, trim, 4, rich=False)
            m.disc(0, 9.6, 0.05, 2.35, YELLOW, 16)  # painted wall ad
            with m.at(0, 9.6, 0):
                m.prism(star(8, 2.1, 1.35), 0.02, 0.08, RED, hide="k")
                m.prism(star(5, 1.15, 0.5), 0.06, 0.13, WHITE, hide="k")
    with wall(m, "k") as ln:
        grid(m, spread(ln, 4, 1.8), ys, 1.15, 1.6, trim, 7, rich=False)
        m.rect(0, 0, 0.05, 1.5, 2.5, dark)
    roof(m, W, D, H, "#8d86a6", brick, trim)
    # water tower
    tx, tz = -2.7, -1.0
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.tube([(tx + sx * 1.35, H, tz + sz * 1.35), (tx + sx * 1.05, H + 2.7, tz + sz * 1.05)], 0.15, iron, 4, caps=False)
        m.tube([(tx + sx * 1.3, H + 0.4, tz + 1.3), (tx - sx * 1.1, H + 2.4, tz + 1.1)], 0.07, iron, 4, caps=False)
        m.tube([(tx + 1.3, H + 0.4, tz + sx * 1.3), (tx + 1.1, H + 2.4, tz - sx * 1.1)], 0.07, iron, 4, caps=False)
    m.box(tx, H + 2.6, tz, 3.3, 0.2, 3.3, iron)
    m.lathe(tx, H + 2.8, tz, [(1.6, 0), (1.6, 0.45), (1.63, 0.6), (1.57, 0.75), (1.57, 2.0), (1.6, 2.15), (1.54, 2.3), (1.54, 3.0)],
            [WOOD, WOOD, iron, WOOD, "#cf8a4c", iron, WOOD], 12, hide="b")
    m.lathe(tx, H + 5.75, tz, [(1.85, 0), (0.25, 1.35), (0.2, 1.55), (0, 1.6)], [DRED, YELLOW, YELLOW], 12)
    hatch(m, 3.2, H, -2.6, dark, trim, "#1f7f63")
    vent(m, 0.7, H, 2.6)
    vent(m, 0.7, H, -3.4, 0.8)
    m.box(3.4, H, 1.9, 2.6, 0.5, 1.8, WOOD, hide="b")  # pigeon loft
    m.box(3.4, H + 0.5, 1.9, 2.4, 1.0, 1.5, YELLOW, hide="b")
    m.box(3.4, H + 1.5, 1.95, 2.8, 0.16, 2.0, "#1f7f63")
    for k in range(3):
        m.rect(2.65 + k * 0.75, H + 0.75, 2.68, 0.45, 0.5, INK)
    for x, z in ((2.9, 1.7), (3.8, 2.2)):
        m.ball(x, H + 1.86, z, 0.22, WHITE, 6, 4, s=(1.4, 1, 1))
        m.ball(x + 0.26, H + 2.08, z, 0.13, CHROME, 6, 4)


def building_d(m: Model) -> None:
    """Glass bank: columned stone base, blue curtain wall, gold coin sign and a giant piggy bank on the roof."""
    stone, lit, mull, gold = "#e8e2d4", "#fffaf0", "#f4f7ff", GOLD
    H0, H = 6.2, 22.2
    m.box(0, 0, 0, W, H0, D, stone, hide="bt")
    m.box(0, 0, 0, W + 0.4, 0.6, D + 0.4, DSTONE, hide="b")
    m.box(0, H0, 0, W + 0.5, 0.45, D + 0.5, lit, hide="b")
    w, d = 10.8, 8.8
    m.box(0, H0, 0, w, H - H0, d, "#2f7fc4", hide="bt")
    floors = 6
    fh = (H - H0 - 0.6) / floors
    blues = ("#2f6fc0", "#3f97d8", "#58b4e6", "#2a5aa8")
    for side in "frkl":
        with wall(m, side, w, d) as ln:
            n = 5 if side in "fk" else 4
            cw = ln / n
            for f in range(floors):
                y = H0 + 0.55 + f * fh
                m.box(0, y - 0.12, 0.1, ln + 0.4, 0.26, 0.24, mull, hide="k")
                for i in range(n):
                    x = -ln / 2 + cw * (i + 0.5)
                    k = (i * 7 + f * 4 + len(side) + (i * f) % 3) % 9
                    lit_up = k == 0
                    m.rect(x, y + 0.14, 0.05, cw, fh - 0.26, LIT if lit_up else blues[k % 4], glow=lit_up)
            for i in range(n + 1):
                m.box(-ln / 2 + cw * i, H0 + 0.45, 0.12, 0.2, H - H0 - 0.45, 0.24, mull, hide="kbt")
            # one big diagonal reflection across the whole face, in the comic manner
            if side in "fr":
                for off, ww in ((0.0, 1.5), (2.1, 0.6)):
                    y0, y1 = H0 + 4.5, H - 1.3
                    m.quad([(-2.9 + off, y0, 0.08), (-2.9 + off + ww, y0, 0.08), (0.6 + off + ww, y1, 0.08), (0.6 + off, y1, 0.08)], (0, 0, 1), "#a9e0f5")
    with wall(m, "f"):
        # portico
        m.box(0, 0, 0.9, 10.6, 0.35, 2.0, lit, hide="bk")
        m.box(0, 0, 1.2, 11.4, 0.18, 2.4, DSTONE, hide="bk")
        for x in (-4.6, -2.75, 2.75, 4.6):
            m.box(x, 0.35, 1.2, 1.0, 0.25, 1.0, stone, hide="b")
            m.lathe(x, 0.6, 1.2, [(0.42, 0), (0.36, 3.6), (0.52, 3.85)], [lit, gold], 10, hide="b")
        m.box(0, 4.45, 0.95, 10.8, 0.65, 1.9, lit, hide="k")
        m.prism([(-5.7, 5.1), (5.7, 5.1), (0, 7.3)], 0, 1.95, stone, hide="k")
        m.prism([(-4.3, 5.3), (4.3, 5.3), (0, 6.95)], 1.95, 2.0, "#2f6fc0", hide="k")
        with m.at(0, 6.5, 2.0):  # coin sign
            with m.at(rx=90):
                m.lathe(0, 0, 0, [(1.35, 0), (1.35, 0.3), (1.12, 0.36), (1.12, 0.26), (0, 0.26)], [DGOLD, "#ffe07a", DGOLD, gold], 16, hide="b")
            with m.at(0, 0, 0.28):
                m.prism(star(5, 0.82, 0.38), 0, 0.14, "#ffe99a", hide="k")
        # vault door
        m.rect(0, 0.35, 0.06, 3.9, 4.0, DSTONE)
        with m.at(0, 2.35, 0.05, rx=90):
            m.lathe(0, 0, 0, [(1.75, 0), (1.75, 0.35), (1.4, 0.45), (1.35, 0.3), (0, 0.3)], [STEEL, CHROME, STEEL, "#c6d0e4"], 16, hide="b")
        for i in range(8):
            a = math.pi * i / 4
            m.box(1.56 * math.sin(a), 2.35 + 1.56 * math.cos(a) - 0.1, 0.46, 0.2, 0.2, 0.12, gold)
        for i in range(3):
            with m.at(0, 2.35, 0.42, rz=i * 60):
                m.box(0, -0.85, 0, 0.14, 1.7, 0.14, gold)
        for sx in (-1, 1):
            m.rect(sx * 3.7, 1.1, 0.06, 1.0, 2.7, gold)
            m.rect(sx * 3.7, 1.25, 0.1, 0.76, 2.4, LIT, glow=True)
    for side in "rkl":
        with wall(m, side) as ln:
            for x in spread(ln, 4, 1.7):
                m.rect(x, 1.3, 0.05, 1.4, 3.5, gold)
                m.rect(x, 1.45, 0.1, 1.1, 3.2, GLASS)
    roof(m, w, d, H, "#a9d4e8", mull, lit, h=0.6)
    # piggy bank on a plinth
    m.box(0, H, 0, 6.4, 0.5, 4.6, gold, 0.1, hide="b")
    pink, dp, lp = "#ff8fb0", "#d9567f", "#ffb9cd"
    with m.at(0, H + 0.5, 0, ry=-28):
        for sx in (-1, 1):
            for sz in (-1, 1):
                m.lathe(sx * 1.15, 0, sz * 0.75, [(0.42, 0), (0.42, 0.18), (0.5, 1.3)], [dp, pink], 8, hide="b")
        with m.at(0, 2.35, 0, rz=-90):
            m.lathe(0, 0, 0, [(0, -2.1), (0.95, -1.8), (1.6, -1.0), (1.78, 0), (1.6, 0.95), (1.05, 1.7), (0.7, 1.95)], pink, 14)
            m.lathe(0, 1.85, 0, [(0.78, 0), (0.78, 0.55), (0.66, 0.62)], [lp, lp], 10)
            for sz in (-1, 1):
                m.box(0.0, 2.46, sz * 0.26, 0.42, 0.05, 0.2, dp)
        m.box(-0.15, 4.0, 0, 1.3, 0.16, 0.34, INK)  # slot
        with m.at(-0.15, 4.5, 0, rx=90, rz=0):
            m.lathe(0, -0.09, 0, [(0.85, 0), (0.85, 0.18)], gold, 14)
            for s in (-1, 1):
                with m.at(0, 0.1 * s, 0, rx=-90):
                    m.prism(star(5, 0.5, 0.22), 0, 0.03 * s, "#ffe99a", hide="k")
        for sz in (-1, 1):
            m.solid([(1.0, 3.6, sz * 0.7), (1.65, 3.25, sz * 0.75), (1.2, 3.35, sz * 1.25), (1.55, 4.35, sz * 1.2)], [(0, 1, 2), (0, 1, 3), (1, 2, 3), (2, 0, 3)], dp)
            m.ball(1.83, 2.95, sz * 0.72, 0.2, INK, 8, 5)
        m.tube([(-2.05, 2.5, 0), (-2.45, 2.75, 0.1), (-2.6, 2.45, 0.25), (-2.4, 2.3, 0.1)], [0.14, 0.12, 0.1, 0.06], dp, 6)
    ac(m, -4.2, H, -3.1, 0.8)
    ac(m, 4.2, H, -3.1, 0.8)


def building_e(m: Model) -> None:
    """Movie palace: stepped fin facade, blank lit marquee, blade sign, barrel roof with searchlights."""
    wallc, cream, red, teal, gold = "#f08a5a", "#ffeccb", "#d92b3a", "#1a8f9c", GOLD
    H = 11.0
    m.box(0, 0, -0.8, W, H, D - 1.6, wallc, hide="bt")
    # facade slab in steps
    for w, h, z, c in ((W, 12.4, 0.0, cream), (8.6, 14.6, 0.25, wallc), (5.6, 16.4, 0.5, cream)):
        m.box(0, 0, 4.0 + z / 2, w, h, 1.6 + z, c, hide="b")
        m.box(0, h, 4.0 + z / 2, w + 0.3, 0.3, 1.9 + z, gold)
    with wall(m, "f"):
        with m.at(z=0.3):  # fluted fins rising to a star
            for i in range(5):
                x = (i - 2) * 1.05
                m.box(x, 6.2, 0.2, 0.42, 11.2 - abs(i - 2) * 1.0, 0.45, red if i % 2 == 0 else teal, hide="kb")
        with m.at(0, 18.6, -0.4):
            m.prism(star(5, 1.55, 0.7), 0, 0.4, gold, shrink=0.85)
            m.prism(star(5, 1.55, 0.7), 0, -0.4, gold, shrink=0.85)
            m.prism(star(5, 0.95, 0.42), 0.4, 0.46, LIT, glow=True, hide="k")
        for sx in (-1, 1):
            m.rect(sx * 5.1, 6.8, 0.05, 0.9, 4.4, teal)
            for k in range(4):
                m.disc(sx * 5.1, 7.4 + k * 1.05, 0.1, 0.32, YELLOW, 8)
            m.rect(sx * 3.5, 6.9, 0.17, 0.9, 5.6, gold)
            m.rect(sx * 3.5, 7.1, 0.22, 0.6, 5.2, GLASS)
        # marquee: blank glowing boards in a trapezoid canopy
        my = 4.1
        with m.at(0, my, 0, rx=90):
            m.prism([(-5.4, 0), (5.4, 0), (3.6, 2.4), (-3.6, 2.4)], -2.0, 0, red)
            m.prism([(-5.55, 0), (5.55, 0), (3.7, 2.5), (-3.7, 2.5)], -2.3, -2.0, gold)
            m.prism([(-5.55, 0), (5.55, 0), (3.7, 2.5), (-3.7, 2.5)], -0.22, 0, gold)
        m.rect(0, my + 0.42, 2.44, 6.5, 1.35, "#fff7dc", glow=True)
        for k in (0.8, 1.25):
            m.rect(0, my + k, 2.48, 6.3, 0.05, STEEL)
        ang = math.degrees(math.atan2(2.4, 1.8))
        for sx in (-1, 1):
            with m.at(sx * 4.5, my + 0.42, 1.2, ry=sx * ang):
                m.rect(0, 0, 0.04, 2.5, 1.35, "#fff7dc", glow=True)
        for i in range(13):  # chaser bulbs
            x = -3.6 + i * 0.6
            m.box(x, my + 2.06, 2.5, 0.2, 0.2, 0.16, "#ffe27a" if i % 2 else WHITE, glow=True, hide="k")
            m.box(x, my + 0.02, 2.5, 0.2, 0.2, 0.16, WHITE if i % 2 else "#ffe27a", glow=True, hide="k")
        for i in range(10):  # lights on top read from the camera
            m.box(-4.05 + i * 0.9, my + 2.3, 0.55 + (0.0 if i in (0, 9) else 1.45), 0.26, 0.2, 0.26, "#ffe27a", glow=True, hide="b")
        # lobby
        m.box(0, 0, 0.1, W + 0.1, 0.5, 0.3, teal, hide="kb")
        m.box(0, 0, 0.8, 1.7, 2.3, 1.4, red, hide="bk")
        m.box(0, 2.3, 0.8, 2.0, 0.3, 1.7, gold)
        m.rect(0, 1.05, 1.55, 1.2, 0.95, LIT, glow=True)
        for x in (-3.0, -1.75, 1.75, 3.0):
            m.rect(x, 0, 0.32, 1.1, 2.9, gold)
            m.rect(x, 0.12, 0.36, 0.86, 2.6, "#7d1f38")
            m.disc(x, 1.75, 0.4, 0.28, LIT, 8, glow=True)
        for sx, c1, c2 in ((-1, CYAN, YELLOW), (1, MAGENTA, CREAM)):  # poster frames, pictures only
            m.box(sx * 4.95, 0.85, 0.1, 1.45, 2.2, 0.2, gold, hide="k")
            m.rect(sx * 4.95, 1.0, 0.24, 1.15, 1.9, c1)
            m.disc(sx * 4.95, 2.1, 0.28, 0.42, c2, 10)
            m.quad([(sx * 4.95 - 0.55, 1.02, 0.28), (sx * 4.95 + 0.55, 1.02, 0.28), (sx * 4.95 + 0.1, 1.9, 0.28)], (0, 0, 1), INK)
        # blade sign on the right
        with m.at(5.15, 6.9, 0.0):
            m.box(0, 0, 0.95, 0.5, 6.4, 1.6, red, 0.08)
            m.box(0, 6.4, 0.95, 0.7, 0.35, 1.9, gold)
            m.box(0, -0.35, 0.95, 0.7, 0.35, 1.9, gold)
            for s in (-1, 1):
                with m.at(s * 0.25, 0, 0.95, ry=90 * s):
                    m.rect(0, 0.45, 0.03, 1.05, 5.5, "#fff7dc", glow=True)
            for k in range(7):
                m.box(0, 0.4 + k * 0.88, 1.78, 0.24, 0.24, 0.14, "#ffe27a", glow=True, hide="k")
            m.ball(0, 7.15, 0.95, 0.42, "#ffe27a", 8, 6, glow=True)
    for side in "rl":
        with wall(m, side):
            for x in (-3.4, -0.9, 1.6):
                m.box(x, 0, 0.12, 0.5, H, 0.3, cream, hide="kb")
            for x in (-2.15, 0.35):
                m.rect(x, 1.2, 0.05, 1.5, 3.6, teal)
                m.disc(x, 7.6, 0.05, 0.85, teal, 12)
                m.disc(x, 7.6, 0.1, 0.55, YELLOW, 12)
    with wall(m, "k"):
        for x in (-3.6, 3.6):
            m.rect(x, 0, 0.05, 1.8, 2.8, red)
        m.rect(0, 0, 0.05, 3.2, 3.6, teal)
        for x in (-4.4, -1.5, 1.5, 4.4):
            m.rect(x, 6.4, 0.05, 1.3, 2.2, GLASS)
    # barrel auditorium roof in bold ribs
    n, z0, z1 = 9, -4.8, 3.2
    ring = [(5.75 * math.cos(math.pi * i / n), H + 0.1 + 3.0 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    m.box(0, H, -0.8, W + 0.2, 0.3, D - 1.4, cream, hide="b")
    for k in range(5):
        za, zb = z0 + (z1 - z0) * k / 5, z0 + (z1 - z0) * (k + 1) / 5
        for i in range(n):
            (xa, ya), (xb, yb) = ring[i], ring[i + 1]
            mid = math.pi * (i + 0.5) / n
            m.quad([(xa, ya + 0.2, za), (xb, yb + 0.2, za), (xb, yb + 0.2, zb), (xa, ya + 0.2, zb)], (math.cos(mid), math.sin(mid), 0), teal if k % 2 == 0 else "#38b3bd")
    m.quad([(x, y + 0.2, z0) for x, y in ring], (0, 0, -1), cream)
    for x, ry, rx in ((-3.3, 24, 32), (3.0, -20, 40)):  # searchlights
        yy = H + 2.6
        m.box(x, yy - 0.7, 0.6, 1.3, 1.0, 1.3, DARK, hide="b")
        with m.at(x, yy + 0.95, 0.6, ry=ry, rx=rx):
            m.lathe(0, -0.6, 0, [(0.35, 0), (0.75, 0.35), (0.85, 1.3), (0.95, 1.35), (0.95, 1.5)], [STEEL, CHROME, gold, gold], 10)
            m.disc(0, 0.92, 0, 0.8, "#fff7dc", 10, glow=True, facing=(0, 1, 0), phase=0.5)


GLOBE = (  # rows from south to north, 18 columns of 20 degrees, # is land
    "..................",
    "....#.......#...##",
    "....##.....##...##",
    "...###.....###..#.",
    "...###....#####...",
    "..##.....#######.#",
    ".####....########.",
    "#####...#########.",
    "..####.##########.",
    "...##.............",
)


def globe(m: Model, x: float, y: float, z: float, r: float) -> None:
    cols, rows = len(GLOBE[0]), len(GLOBE)
    vs: list[V3] = [(0, -r, 0), (0, r, 0)]
    for j in range(1, rows):
        t = math.pi * j / rows
        vs += [(r * math.sin(t) * math.sin(2 * math.pi * i / cols), -r * math.cos(t), r * math.sin(t) * math.cos(2 * math.pi * i / cols)) for i in range(cols)]
    fs: list[tuple[int, ...]] = []
    cs: list[str] = []
    for j in range(rows):
        for i in range(cols):
            k = (i + 1) % cols
            a, b = 2 + (j - 1) * cols, 2 + j * cols
            fs.append((0, b + k, b + i) if j == 0 else (a + i, a + k, 1) if j == rows - 1 else (a + i, a + k, b + k, b + i))
            cs.append("#6fc24a" if GLOBE[j][i] == "#" else WHITE if j in (0, rows - 1) else "#2f8fe0")
    with m.at(x, y, z):
        m.solid(vs, fs, cs)


def building_f(m: Model) -> None:
    """Newspaper office: striped limestone, giant blank front page, clock, lit news ticker and a rooftop globe."""
    stone, lit, navy, gold = "#b9c6e4", "#eef3ff", "#2c4080", GOLD
    H = 17.6
    m.box(0, 0, 0, W, H, D, stone, hide="bt")
    m.box(0, 0, 0, W + 0.3, 0.8, D + 0.3, navy, hide="b")
    ys = [6.4, 9.2, 12.0, 14.7]
    with wall(m, "f"):
        grid(m, [-5.0, 5.0], ys, 1.15, 1.8, lit, 1)
        for x in (-5.85, -4.15, 4.15, 5.85):
            m.box(x, 4.9, 0.14, 0.34, H - 5.2, 0.3, lit, hide="kbt")
        # front page billboard
        m.box(0, 5.6, 0.25, 7.6, 10.6, 0.5, navy, hide="k")
        with m.at(0, 5.6, 0.52):
            m.rect(0, 0.3, 0, 7.0, 10.0, "#fbf3dc")
            m.rect(0, 8.75, 0.05, 6.2, 1.1, INK)
            for i in range(5):  # masthead blocks stand in for lettering
                m.rect(-2.4 + i * 1.2, 9.0, 0.09, 0.85, 0.6, YELLOW)
            m.rect(0, 8.4, 0.05, 6.2, 0.12, INK)
            m.rect(-1.0, 7.2, 0.05, 4.2, 0.75, RED)
            m.rect(2.25, 7.2, 0.05, 1.7, 0.75, INK)
            m.rect(-1.0, 3.3, 0.05, 4.2, 3.5, CYAN)  # picture: sun, skyline, flying caped speck
            m.disc(-1.9, 5.7, 0.09, 0.8, YELLOW, 14)
            for x, w, h in ((-2.75, 0.7, 1.2), (-2.0, 0.6, 1.9), (-1.3, 0.8, 0.9), (-0.45, 0.6, 1.6), (0.4, 0.8, 1.1)):
                m.rect(x + 0.05, 3.3, 0.09, w, h, navy)
            m.quad([(-0.9, 5.0, 0.13), (0.75, 6.2, 0.13), (0.3, 5.3, 0.13), (-0.2, 4.85, 0.13)], (0, 0, 1), RED)
            m.disc(0.72, 6.05, 0.15, 0.2, "#ffd2a8", 8)
            for i in range(7):
                m.rect(2.25, 6.6 - i * 0.5, 0.05, 1.7 if i % 3 != 2 else 1.1, 0.2, STEEL)
            for i in range(4):
                for x in (-2.15, 0.05, 2.25):
                    m.rect(x, 2.7 - i * 0.55, 0.05, 1.75, 0.22, STEEL if (i, x) != (3, 2.25) else MAGENTA)
        # ticker
        m.box(0, 4.35, 0.3, W + 0.5, 0.95, 0.75, navy, hide="k")
        m.box(0, 4.55, 0.33, W + 0.54, 0.55, 0.76, "#ffca3a", glow=True, hide="kbt")
        for i in range(9):
            m.rect(-5.4 + i * 1.35, 4.68, 0.73, (0.9, 0.5, 1.05)[i % 3], 0.28, navy)
        # ground floor
        for x in (-4.3, 4.3):
            m.rect(x, 0.9, 0.05, 2.9, 3.1, lit)
            m.rect(x, 1.1, 0.1, 2.6, 2.7, LIT, glow=True)
            m.box(x, 0.8, 0.2, 2.6, 1.2, 0.35, STEEL, hide="kb")  # press in the window
            for s in (-0.6, 0.6):
                with m.at(x + s, 2.0, 0.22, rx=90):
                    m.cyl(0, 0, 0, 0.42, 0.14, DARK, 8, hide="b")
        m.box(0, 0, 0.35, 4.6, 4.2, 0.9, lit, hide="kb")
        m.rect(0, 0, 0.82, 3.4, 3.4, gold)
        for x in (-0.8, 0.8):
            m.rect(x, 0.05, 0.86, 1.35, 3.1, GLASS)
            m.quad([(x - 0.35, 0.2, 0.9), (x, 0.2, 0.9), (x + 0.4, 3.0, 0.9), (x + 0.05, 3.0, 0.9)], (0, 0, 1), GLINT)
        # top band
        m.box(0, H - 0.35, 0.25, W + 0.5, 0.55, 0.6, navy, hide="k")
    for side in "rl":
        with wall(m, side) as ln:
            grid(m, spread(ln, 4, 1.42), [1.6, *ys], 1.15, 1.8, lit, 5, rich=False)
            for x in (-4.75, -2.33, 0, 2.33, 4.75):
                m.box(x, 0.8, 0.12, 0.3, H - 0.8, 0.26, lit, hide="kb")
    with wall(m, "k") as ln:
        grid(m, spread(ln, 5, 1.5), [1.6, *ys], 1.15, 1.8, lit, 8, rich=False)
    roof(m, W, D, H, "#7f8fc0", stone, lit)
    # globe on its stand
    m.lathe(0, H, -0.6, [(3.6, 0), (3.6, 0.4), (2.9, 0.5), (2.9, 1.0), (1.3, 1.2), (1.0, 1.7)], [lit, lit, navy, navy, gold], 12, hide="b")
    gy, gr = H + 4.3, 2.6
    with m.at(0, gy, -0.6, rz=-20, ry=-30):
        globe(m, 0, 0, 0, gr)
        m.lathe(0, 0, 0, [(0.16, -gr - 0.45), (0.16, -gr + 0.1)], gold, 6)
        m.lathe(0, 0, 0, [(0.16, gr - 0.1), (0.3, gr + 0.4), (0, gr + 0.6)], gold, 6)
    with m.at(0, gy, -0.6, ry=-30, rz=-20):  # meridian arm
        arc: list[V2] = []
        for i in range(11):
            a = math.radians(-92 + 184 * i / 10)
            arc.append(((gr + 0.62) * math.cos(a), (gr + 0.62) * math.sin(a)))
        for i in range(10):
            a = math.radians(-92 + 184 * (10 - i) / 10)
            arc.append(((gr + 0.28) * math.cos(a), (gr + 0.28) * math.sin(a)))
        a = math.radians(-92)
        arc.append(((gr + 0.28) * math.cos(a), (gr + 0.28) * math.sin(a)))
        m.prism(arc, -0.22, 0.22, gold)
    hatch(m, -4.4, H, -3.3, stone, navy, RED)
    ac(m, 4.4, H, -3.3, 0.9)
    with m.at(4.3, H, 3.2):  # bundles of papers by the edge
        for i, (x, z) in enumerate(((0, 0), (-1.0, 0.2), (-0.5, -0.1))):
            y = 0.7 if i == 2 else 0
            m.box(x, y, z, 0.9, 0.7, 0.7, PAPER, hide="b")
            m.box(x, y - 0.01, z, 0.14, 0.73, 0.74, RED, hide="b")
    with m.at(-4.5, H, 2.6):  # aerial
        m.tube([(0, 0, 0), (0, 4.2, 0)], [0.14, 0.05], RED, 5)
        for k in range(3):
            m.box(0, 2.2 + k * 0.7, 0, 1.6 - k * 0.45, 0.09, 0.09, WHITE)
        m.ball(0, 4.3, 0, 0.2, "#ff4a3a", 6, 4, glow=True)


BUILDINGS = {f.__name__: f for f in (building_a, building_b, building_c, building_d, building_e, building_f)}
