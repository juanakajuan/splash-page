"""python3 scraps.py   draws assets/drops/scraps.png, the torn comic pieces villains leave behind (4 x 2 cells of 256 px).

Top row: four small cyan scraps. Bottom row: two magenta panels, then two foil covers.
They are about 40 px tall in play, so every piece is one bold shape on one bold colour.
"""
from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence

from PIL import Image

from contract import SCRAP_CELL, SCRAP_GRID, SCRAPS
from ink2d import Canvas, Path, Pt, ell, mix, poly, rr, smooth, star, sticker, svg
from palette import CYAN, DBLUE, GOLD, INK, MAGENTA, RED, WHITE, YELLOW

GRID = 64
RIM = 3.4
Art = Callable[[Canvas, Path], None]


def torn(corners: Sequence[Pt], ragged: Sequence[bool], seed: int, bite: float = 2.6) -> Path:
    """A polygon whose ragged sides are ripped and whose other sides are cut straight."""
    rng = random.Random(seed)
    pts: list[Pt] = []
    for i, (a, rip) in enumerate(zip(corners, ragged, strict=True)):
        b = corners[(i + 1) % len(corners)]
        pts.append(a)
        length = math.dist(a, b)
        nx, ny = (b[1] - a[1]) / length, (a[0] - b[0]) / length
        steps = round(length / 5.5) if rip else 1
        for k in range(1, steps):
            t = (k + rng.uniform(-0.25, 0.25)) / steps
            off = bite * (1 if k % 2 else -1) * rng.uniform(0.35, 1)
            pts.append((a[0] + (b[0] - a[0]) * t + nx * off, a[1] + (b[1] - a[1]) * t + ny * off))
    return poly(pts)


def inset(corners: Sequence[Pt], k: float) -> list[Pt]:
    cx, cy = sum(p[0] for p in corners) / len(corners), sum(p[1] for p in corners) / len(corners)
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in corners]


def piece(corners: Sequence[Pt], ragged: Sequence[bool], seed: int, col: str, art: Art) -> Canvas:
    """White paper fibre along the rip, the printed picture inside it."""
    c = Canvas(GRID, GRID, 16)
    c.fill(torn(corners, ragged, seed), WHITE)
    face = torn(inset(corners, 0.87), ragged, seed + 50, 1.6)
    c.fill(face, col)
    with c.clip(face):
        art(c, face)
    return c


def dotted(c: Canvas, face: Path, col: str) -> None:
    c.dots(face, mix(col, INK, 0.38), 6.4, 0, 3.4, axis=70)


def shout(c: Canvas, face: Path) -> None:
    dotted(c, face, CYAN)
    c.shape(svg("M27 12 L40 10 L36 36 L29 37 Z"), YELLOW, w=3, d=(0, 0))
    c.shape(ell(33, 45, 4.6), YELLOW, w=3, d=(0, 0))


def mask(c: Canvas, face: Path) -> None:
    dotted(c, face, CYAN)
    c.fill(smooth([(6, 26), (20, 23), (32, 29), (44, 23), (58, 26), (54, 40), (42, 43), (32, 36), (22, 43), (10, 40)]), INK)
    for x, s in ((21, 1), (43, -1)):
        with c.at(x, 33, sx=s):
            c.fill(svg("M-7 -4 L7 1 L4 5 L-5 4 Z"), WHITE)


def burst(c: Canvas, face: Path) -> None:
    dotted(c, face, CYAN)
    c.shape(star(34, 34, 8, 20, 10, 8), RED, w=3, d=(0, 0))
    c.fill(star(34, 34, 8, 10, 5, 8), YELLOW)


def speed(c: Canvas, _face: Path) -> None:
    for y in (12, 24, 36, 48):
        c.fill(poly([(4, y + 8), (62, y - 5), (62, y - 1)]), WHITE)
    c.line(poly([(8, 53), (58, 41)], False), INK, 3)


def fist_panel(c: Canvas, face: Path) -> None:
    dotted(c, face, MAGENTA)
    c.fill(star(33, 33, 9, 27, 15, 4), YELLOW)
    c.shape(rr(17, 23, 11, 20, 2), WHITE, w=3, d=(0, 0))
    c.shape(rr(26, 20, 20, 25, 6), RED, w=3, d=(0, 0))
    for y in (28.3, 36.6):
        c.line(poly([(36, y), (45, y)], False), INK, 2.4)


def villain_panel(c: Canvas, face: Path) -> None:
    dotted(c, face, MAGENTA)
    c.fill(svg("M8 64 L14 48 L50 48 L56 64 Z"), INK)
    c.shape(ell(32, 34, 13, 15), WHITE, w=3, d=(0, 0))
    c.fill(svg("M15 25 L20 13 L44 13 L49 25 Z"), INK)
    c.fill(svg("M19 29 L32 33 L45 29 L43 38 L32 37 L21 38 Z"), INK)
    c.line(poly([(27, 43), (37, 42)], False), INK, 2.6)


def cover(masthead: str, hero: Callable[[Canvas], None], seed: int) -> Canvas:
    """A whole issue: straight edges, one bitten corner, sunburst and masthead."""
    corners = [(11, 5), (53, 5), (53, 59), (22, 59), (11, 49)]
    c = Canvas(GRID, GRID, 16)
    c.fill(torn(corners, [False, False, False, True, False], seed, 1.8), WHITE)
    face = torn([(14.5, 8.5), (49.5, 8.5), (49.5, 55.5), (24, 55.5), (14.5, 46.5)], [False, False, False, True, False], seed, 1.2)
    c.fill(face, YELLOW)
    with c.clip(face):
        for i in range(10):
            a = math.tau * i / 10
            c.fill(poly([(32, 38), (32 + 50 * math.cos(a), 38 + 50 * math.sin(a)), (32 + 50 * math.cos(a + 0.3), 38 + 50 * math.sin(a + 0.3))]), GOLD)
        hero(c)
        c.fill(rr(10, 4, 44, 15), masthead)
        c.line(poly([(10, 19), (54, 19)], False), INK, 2.4)
        for i, x in enumerate((19, 26, 33, 40)):
            c.fill(rr(x, 10.5 + i % 2, 5, 6), WHITE)
    return c


def caped(c: Canvas) -> None:
    c.shape(svg("M8 62 L15 40 L49 40 L56 62 Z"), RED, w=2.6, d=(0, 0))
    c.shape(svg("M20 62 L23 47 L41 47 L44 62 Z"), DBLUE, w=2.6, d=(0, 0))
    c.shape(rr(23, 24, 18, 25, 7), WHITE, w=2.6, d=(0, 0))
    c.fill(svg("M21 30 L32 33 L43 30 L42 38 L32 37 L22 38 Z"), RED)
    c.fill(svg("M22 30 L23 22 L41 22 L42 30 L32 27 Z"), INK)


def bolt(c: Canvas) -> None:
    c.shape(svg("M37 22 L20 41 L30 41 L25 56 L45 35 L34 35 L43 22 Z"), WHITE, w=3, d=(0, 0))


def cells() -> list[Canvas]:
    return [
        piece([(9, 15), (45, 7), (56, 34), (38, 57), (12, 48)], [True, True, True, True, False], 3, CYAN, shout),
        piece([(6, 17), (54, 9), (59, 41), (34, 54), (10, 50)], [False, True, True, True, True], 8, CYAN, mask),
        piece([(13, 8), (52, 13), (57, 46), (30, 57), (7, 38)], [True, False, True, True, True], 14, CYAN, burst),
        piece([(8, 10), (57, 18), (47, 55), (14, 51)], [True, True, True, True], 21, CYAN, speed),
        piece([(6, 8), (58, 8), (58, 56), (6, 56)], [False, False, True, False], 31, MAGENTA, fist_panel),
        piece([(7, 6), (57, 6), (57, 58), (7, 58)], [False, True, False, False], 44, MAGENTA, villain_panel),
        cover(RED, caped, 52),
        cover(DBLUE, bolt, 57),
    ]


if __name__ == "__main__":
    sheet = Image.new("RGBA", (SCRAP_GRID[0] * SCRAP_CELL, SCRAP_GRID[1] * SCRAP_CELL), (255, 255, 255, 0))
    for n, cell in enumerate(cells()):
        # No white border outside the ink: that is how heroes are told apart.
        sheet.paste(sticker(cell, RIM, 0, SCRAP_CELL // GRID), (n % SCRAP_GRID[0] * SCRAP_CELL, n // SCRAP_GRID[0] * SCRAP_CELL))
    SCRAPS.parent.mkdir(exist_ok=True)
    sheet.save(SCRAPS)
