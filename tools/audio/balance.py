"""Stem balance per section: loudness of each stem over the 300-4000 Hz band, dB relative to the sum. Usage: balance.py song [bars_per_row]"""
from __future__ import annotations

import sys

import numpy as np

import music
from synth import band, eq

name = sys.argv[1]
step = int(sys.argv[2]) if len(sys.argv) > 2 else 4
x = music.SONGS[name]()
spb, bars = music.GRID[name]
stems = {k: (eq(v, band("hp", 300), band("lp", 4000)) ** 2).sum(axis=0) for k, v in music.STEMS.items()}
tot = np.sum(list(stems.values()), axis=0)
print("bar   total " + " ".join(f"{k:>5s}" for k in stems) + "   crest")
for b in range(0, bars, step):
    w = slice(b * 4 * spb, (b + step) * 4 * spb)
    t = tot[w].mean()
    pk, rms = np.abs(x[:, w]).max(), np.sqrt((x[:, w] ** 2).mean())
    print(f"{b + 1:3d} {20 * np.log10(rms):7.1f} " + " ".join(f"{10 * np.log10(v[w].mean() / t + 1e-6):5.0f}" for v in stems.values()) + f"  {20 * np.log10(pk / rms):5.1f}")
