"""python3 crosshair.py   draws assets/brand/crosshair.png, the mouse cursor during a run."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

SIZE, SS = 48, 8
OUT = Path(__file__).resolve().parents[2] / "assets/brand/crosshair.png"
INK, YELLOW, RED = "#14121f", "#ffd12e", "#e5322d"


def mark(d: ImageDraw.ImageDraw, colour: str, grow: float) -> None:
    c = SIZE / 2
    d.ellipse([(c - 14 - grow) * SS] * 2 + [(c + 14 + grow) * SS] * 2, outline=colour, width=round((3 + grow * 2) * SS))
    for x0, y0, x1, y1 in ((-22, -1.5, -8, 1.5), (8, -1.5, 22, 1.5), (-1.5, -22, 1.5, -8), (-1.5, 8, 1.5, 22)):
        d.rectangle([(c + x0 - grow) * SS, (c + y0 - grow) * SS, (c + x1 + grow) * SS, (c + y1 + grow) * SS], fill=colour)


image = Image.new("RGBA", (SIZE * SS, SIZE * SS), (0, 0, 0, 0))
draw = ImageDraw.Draw(image)
mark(draw, INK, 1.8)
mark(draw, YELLOW, 0)
mid = SIZE * SS / 2
for radius, colour in ((4.0, INK), (2.2, RED)):
    draw.ellipse([mid - radius * SS] * 2 + [mid + radius * SS] * 2, fill=colour)
image.resize((SIZE, SIZE), Image.Resampling.LANCZOS).save(OUT)
