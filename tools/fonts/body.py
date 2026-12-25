# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools", "numpy", "pillow", "uharfbuzz"]
# ///
"""Builds assets/fonts/SplashBody.ttf from Boogaloo with evenly spaced letters: uv run tools/fonts/body.py

Boogaloo leaves wide holes around "+", "1" and a few other characters. This narrows those, then kerns every pair so the
visible gap between neighbours is close to the same everywhere. The licence reserves the name Boogaloo, hence the new one.
"""

import statistics
from io import BytesIO
from itertools import product
from pathlib import Path

import numpy as np
import uharfbuzz as hb
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(__file__).with_name("Boogaloo-Regular.ttf")
OUT = ROOT / "assets/fonts/SplashBody.ttf"
NAME = "Splash Body"
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+-%'"
PUNCTUATION = ".,:;!?()/&\"×"  # keeps the spacing Boogaloo gave it
SCALE = 1.17  # Boogaloo is drawn small for its size
BAND = 500  # x-height, the part of a line where uneven gaps show
DEPTH = 120  # how far into an open shape such as "c" or "7" still counts as its edge
STRENGTH = 0.75
LIMIT = 110
CLEARANCE = 45  # the least room left between two shapes

Edges = tuple[np.ndarray, np.ndarray]


def reshape(font: TTFont, char: str, size: float, bearing: int) -> None:
    """Scales a glyph about the middle of the digits and gives it the same bearing on both sides."""
    glyphs = font.getGlyphSet()
    name = font.getBestCmap()[ord(char)]
    bounds = BoundsPen(glyphs)
    glyphs[name].draw(bounds)
    left, low, right, high = bounds.bounds
    zero = BoundsPen(glyphs)
    glyphs[font.getBestCmap()[ord("0")]].draw(zero)
    middle = (zero.bounds[1] + zero.bounds[3]) / 2 if size != 1 else (low + high) / 2
    pen = TTGlyphPen(glyphs)
    glyphs[name].draw(TransformPen(pen, (size, 0, 0, size, bearing - left * size, middle - (low + high) / 2 * size)))
    font["glyf"][name] = pen.glyph()
    font["hmtx"][name] = (round((right - left) * size) + 2 * bearing, bearing)


def edges(face: ImageFont.FreeTypeFont, char: str) -> Edges:
    """Left and right ink edge on every row from the descender to the capitals, with NaN where a row is empty."""
    image = Image.new("L", (1600, 1500))
    ImageDraw.Draw(image).text((300, 1100), char, font=face, fill=255, anchor="ls")
    ink = np.array(image) > 128
    empty = ~ink.any(axis=1)
    left = ink.argmax(axis=1) - 300.0
    right = 1600.0 - ink[:, ::-1].argmax(axis=1) - 300.0
    left[empty] = np.nan
    right[empty] = np.nan
    return left, right


def measure(data: bytes) -> tuple[dict[str, float], dict[str, float]]:
    """The visible gap and the closest approach of every pair, in font units, existing kerning included."""
    shaper = hb.Font(hb.Face(data))
    face = ImageFont.truetype(BytesIO(data), 1000)
    ink = {char: edges(face, char) for char in LETTERS}
    gaps: dict[str, float] = {}
    nearest: dict[str, float] = {}
    rows = slice(1100 - BAND, 1100)
    for a, b in product(LETTERS, LETTERS):
        buffer = hb.Buffer()
        buffer.add_str(a + b)
        buffer.guess_segment_properties()
        hb.shape(shaper, buffer, {"liga": False})
        advance = buffer.glyph_positions[0].x_advance
        right, left = ink[a][1], ink[b][0]
        inner_right = np.fmax(right[rows], np.nanmax(right) - DEPTH)
        inner_left = np.fmin(left[rows], np.nanmin(left) + DEPTH)
        gaps[a + b] = float((advance + inner_left - inner_right).mean())
        # Compare rows a little apart too, so diagonals cannot touch.
        close = [np.roll(left, shift) - right for shift in range(-40, 41, 10)]
        both = np.array(close)
        nearest[a + b] = advance + float(np.nanmin(both)) if not np.isnan(both).all() else 9999.0
    return gaps, nearest


def save(font: TTFont) -> bytes:
    out = BytesIO()
    font.save(out)
    return out.getvalue()


def main() -> None:
    font = TTFont(SOURCE)
    assert font["head"].unitsPerEm == 1000
    for char in "+×":
        reshape(font, char, 0.72, 42)
    reshape(font, "1", 1.0, 52)
    gaps, nearest = measure(save(font))
    lower = [gaps[a + b] for a, b in product("abcdefghijklmnopqrstuvwxyz", repeat=2)]
    target = statistics.median(lower)
    cmap = font.getBestCmap()
    shaper = hb.Font(hb.Face(save(font)))
    rules: list[str] = []
    for pair in map("".join, product(LETTERS + PUNCTUATION, repeat=2)):
        change = 0.0
        if pair in gaps:
            change = max(-LIMIT, min(LIMIT, (target - gaps[pair]) * STRENGTH))
            change = max(change, min(0.0, CLEARANCE - nearest[pair]))
        buffer = hb.Buffer()
        buffer.add_str(pair)
        buffer.guess_segment_properties()
        hb.shape(shaper, buffer, {"liga": False})
        # The new table replaces the old kerning, so carry that over as well.
        names = [cmap[ord(char)] for char in pair]
        total = round(buffer.glyph_positions[0].x_advance - font["hmtx"][names[0]][0] + change)
        if total:
            rules.append(f"pos {names[0]} {names[1]} {total};")
    addOpenTypeFeaturesFromString(font, "feature kern {\n" + "\n".join(rules) + "\n} kern;", tables=["GPOS"])
    after, _ = measure(save(font))
    font["head"].unitsPerEm = round(1000 / SCALE)
    if "DSIG" in font:
        del font["DSIG"]
    names = font["name"]
    for record in list(names.names):
        if record.nameID in (1, 3, 4, 16):
            names.setName(NAME, record.nameID, record.platformID, record.platEncID, record.langID)
        elif record.nameID == 6:
            names.setName(NAME.replace(" ", "") + "-Regular", 6, record.platformID, record.platEncID, record.langID)
    font.save(OUT)
    for label, table in (("before", gaps), ("after", after)):
        print(f"{label}: gap {statistics.mean(table.values()):.0f}, spread {statistics.pstdev(table.values()):.0f}")


if __name__ == "__main__":
    main()
