"""The slice of DESIGN.md that this folder must satisfy. Shared by the builders and check.py."""
from __future__ import annotations

from pathlib import Path
from typing import Literal, NamedTuple

ROOT = Path(__file__).resolve().parents[2]
PROPS_DIR = ROOT / "assets/props"
ICONS_DIR = ROOT / "assets/icons"
WORDS_DIR = ROOT / "assets/words"
BRAND_DIR = ROOT / "assets/brand"
SCRAPS = ROOT / "assets/drops/scraps.png"
FONT = ROOT / "assets/fonts/Bangers-Regular.ttf"

Range = tuple[float, float]


class Prop(NamedTuple):
    x: Range
    y: Range
    z: Range
    origin: Literal["ground", "centre"] = "ground"
    budget: int = 4500
    nodes: tuple[str, ...] = ()
    glow: bool = False


# Buildings keep a 12 x 10 m body; cornices, stoops and awnings may overhang the pavement a little.
_B = dict(x=(11.9, 13.4), z=(9.9, 12.7), budget=9000, glow=True)
_CAR = dict(y=(1.3, 2.0), glow=True)

PROPS: dict[str, Prop] = {
    "building_a": Prop(y=(12, 30), **_B),
    "building_b": Prop(y=(12, 30.1), **_B),
    "building_c": Prop(y=(12, 30), **_B),
    "building_d": Prop(y=(12, 30), **_B),
    "building_e": Prop(y=(12, 30), **_B),
    "building_f": Prop(y=(12, 30), **_B),
    "car": Prop(x=(1.7, 2.3), z=(4.2, 5.05), **_CAR),
    "taxi": Prop(x=(1.7, 2.3), z=(4.2, 5.05), **_CAR),
    "police": Prop(x=(1.7, 2.3), z=(4.2, 5.05), **_CAR),
    "van": Prop(x=(1.8, 2.5), y=(1.9, 2.7), z=(4.2, 5.05), glow=True),
    "statue": Prop(x=(4, 7), y=(4.7, 5.6), z=(4, 7)),
    "hydrant": Prop((0.4, 0.9), (0.7, 1.1), (0.3, 0.9)),
    "bench": Prop((1.5, 2.2), (0.7, 1.1), (0.5, 0.9)),
    "lamp": Prop((0.4, 1.8), (3.8, 5.2), (0.3, 1.2), glow=True),
    "trash": Prop((0.5, 1.1), (0.8, 1.4), (0.5, 0.9)),
    "mailbox": Prop((0.5, 0.9), (1.1, 1.6), (0.5, 0.9)),
    "phonebooth": Prop((0.9, 1.4), (2.2, 3.2), (0.9, 1.6), glow=True),
    "newsstand": Prop((2.2, 3.6), (2.2, 3.1), (1.4, 2.6)),
    "hotdog": Prop((1.6, 3.0), (1.9, 3.0), (1.0, 2.4)),
    "barrier": Prop((1.6, 2.4), (0.9, 1.4), (0.4, 0.9), glow=True),
    "dumpster": Prop((1.8, 2.6), (1.2, 2.0), (1.0, 1.7)),
    "trafficlight": Prop((0.4, 3.4), (3.6, 5.2), (0.4, 1.2), glow=True),
    "planter": Prop((1.2, 2.2), (0.8, 1.5), (0.7, 2.0), budget=6000),
    "tree_a": Prop((1.8, 3.6), (3.0, 4.2), (1.8, 3.6), budget=13000),
    "tree_b": Prop((1.5, 3.6), (3.0, 4.2), (1.5, 3.6)),
    "longbox": Prop((0.6, 1.5), (0.5, 1.1), (0.6, 1.5), nodes=("lid",)),
    "disc": Prop((0.6, 0.8), (0.04, 0.25), (0.4, 0.8), "centre"),
    "shield": Prop((0.95, 1.1), (0.95, 1.1), (0.05, 0.35), "centre", glow=True),
    "inkbomb": Prop((0.38, 0.6), (0.4, 0.7), (0.38, 0.6), "centre"),
    "star": Prop((0.35, 0.45), (0.04, 0.2), (0.35, 0.45), "centre"),
    "fist": Prop((0.7, 1.2), (0.7, 1.2), (1.1, 1.3), "centre"),
}

ICONS: list[str] = """
punch laser bolt disc shield stomp inkbomb sidekick tag
knockout redeye thunderhead swarm bulwark tectonic blackflood duo afterburn
muscle cape armor battery magnifier multiverse healing goggles magnet
training vitamins spandex coffee sneakers glove reroll sequel agent royalty
villains monochrome rushed crowd bigpanel doubleink foil crossover
plate_c plate_m plate_y plate_k
aftershock live_wire collectors_edition flash_cell fan_mail
heart ink hotdog longbox skull lock coin leap ult civilian star_full star_empty
ult_halftone ult_ampere ult_moth ult_granite ult_speedline
""".split()

WORDS: list[str] = "pow bam zap krak wham thoom biff splat fwoosh crunch kaboom rescued".split()
# Drawn on a small grid, saved larger: a card shows an icon about 520 px wide on a 4K screen.
ICON_SCALE, WORD_SCALE = 4, 2
ICON_SIZE = (128 * ICON_SCALE, 128 * ICON_SCALE)
WORD_SIZE = (512 * WORD_SCALE, 320 * WORD_SCALE)
SCRAP_CELL, SCRAP_GRID = 256, (4, 2)
