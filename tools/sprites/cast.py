"""All characters and their per-character ink settings."""
import importlib
import numpy as np
from ink import TONES, IDX
CHARS = {}
for m in ("heroes_a", "heroes_b", "villains", "bosses"):
    try: CHARS.update(importlib.import_module(m).CHARS)
    except ModuleNotFoundError as e: print("missing", e)
STYLE = {
    "blank": dict(w_out=2.5, w_in=1.3, w_thin=1.0, cel=dict(ink=TONES[IDX["pgrey"], 1] * .62, hatch=4.2, rough=lambda x, y: 1 + .55 * np.sin(x * .55 + y * .35) * np.sin(y * .8 - x * .21))),
    "primate": dict(w_out=3.4, w_in=2.2, w_thin=1.5, w_paint=1.9), "tyrant": dict(w_out=3.4, w_in=2.2, w_thin=1.5, w_paint=1.9), "editor": dict(w_out=3.4, w_in=2.2, w_thin=1.5, w_paint=1.9),
    "brute": dict(w_out=3.0, w_in=1.9, w_thin=1.4, w_paint=1.7), "sidekick": dict(w_out=2.4, w_in=1.4, w_thin=1.0, w_paint=1.2),
}
