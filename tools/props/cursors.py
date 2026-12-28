"""python3 cursors.py   draws the mouse cursors: assets/brand/cursor_aim.png and cursor_glove.png. Needs rsvg-convert."""
from __future__ import annotations

import subprocess
from pathlib import Path

GRID, PIXELS = 64, 256
OUT = Path(__file__).resolve().parents[2] / "assets/brand"
INK, MAGENTA, YELLOW, RED, ORANGE = "#14121f", "#e8317a", "#ffd12e", "#e5322d", "#f0802a"

HAND = ("M14 5 C10 3 6 6 8 11 L19 33 C14 30 9 31 9 35 C9 38 13 40 16 43 C20 48 24 51 29 52 L46 43 C48 37 47 30 44 25 "
        "C42 20 37 20 36 23 C34 19 29 19 28.5 23 C27 20 24 20 23 22 Z")
SHADE = "M16 43 C20 48 24 51 29 52 L46 43 C48 37 47 30 44 25 C44 35 38 42 28 44 C23 45 19 44 16 43Z"
CUFF = "M26 52 L46 40.5 L51 48 L31 59 Z"
FINGERS = "M28.5 23 L32 30 M36 23 L39 29 M23 22 L26 29"


def path(d: str, fill: str, stroke: str = "none", width: float = 0) -> str:
    return (f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" fill-rule="evenodd" '
            'stroke-linejoin="round" stroke-linecap="round"/>')


def shadow(x: float, y: float, *shapes: str) -> str:
    return f'<g transform="translate({x} {y})">{"".join(path(d, INK, INK, 5) for d in shapes)}</g>'


def circle(r: float) -> str:
    return f"M{32 - r} 32a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0Z"


def aim() -> str:
    """A magenta crosshair, the one colour the hero's powers and the villains leave alone. Hollow, so the villain under it
    can be seen, and edged in white then ink, so it shows up on anything."""
    lines = "M32 7.5 V17 M32 47 V56.5 M7.5 32 H17 M47 32 H56.5"
    layers = [(INK, 12), ("#ffffff", 8.6), (MAGENTA, 4.6)]
    return "".join(path(circle(19), "none", ink, w) + path(lines, "none", ink, w) for ink, w in layers) + "".join(
        path(circle(r), ink) for ink, r in ((INK, 6), ("#ffffff", 4.4), (MAGENTA, 2.8)))


def glove() -> str:
    """A hero's glove, pointing up and left."""
    return "".join([
        shadow(2.5, 2, HAND, CUFF), path(HAND, YELLOW, INK, 5), path(CUFF, RED, INK, 4.4), path(HAND, YELLOW),
        path(SHADE, ORANGE), path(CUFF, RED), path(FINGERS, "none", INK, 2.6),
    ])


for name, art in (("cursor_aim", aim()), ("cursor_glove", glove())):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {GRID} {GRID}">{art}</svg>'
    subprocess.run(["rsvg-convert", "-w", str(PIXELS), "-h", str(PIXELS), "-o", str(OUT / f"{name}.png")], input=svg.encode(), check=True)
