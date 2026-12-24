"""Splash Page score. Usage: python3 music.py [menu run_splash run_tight boss victory defeat]

Motif (E minor): E | B D~ C# B | G Bb A G E. A leap up a fifth and on to the seventh, a dorian slide back,
then a blue-note tumble home. It opens every theme.
"""
from __future__ import annotations

import itertools
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

import numpy as np

from synth import (OUT, SR, F, Track, band, bass_note, bell, brass, compress, convolve_circ, db, drum, eq, eqp, leslie, limit,
                   lufs, midi, organ, pluck, rng, room_ir, spring_ir, theremin, tt, vibes, write_ogg)

QUAL = {"": (0, 4, 7), "m": (0, 3, 7), "m7": (0, 3, 7, 10), "m9": (0, 3, 7, 10, 14), "m6": (0, 3, 7, 9), "7": (0, 4, 7, 10),
        "9": (0, 4, 7, 10, 14), "13": (0, 4, 9, 10, 14), "maj7": (0, 4, 7, 11), "m7b5": (0, 3, 6, 10), "7b9": (0, 4, 7, 10, 13),
        "7#9": (0, 4, 7, 10, 15), "dim": (0, 3, 6, 9), "69": (0, 4, 7, 9, 14), "m69": (0, 3, 7, 9, 14)}


@dataclass(frozen=True)
class Chord:
    beat: float
    dur: float
    root: int  # pitch class
    ivs: tuple[int, ...]

    @property
    def pcs(self) -> tuple[int, ...]:
        return tuple((self.root + i) % 12 for i in self.ivs)


@dataclass(frozen=True)
class Note:
    beat: float
    dur: float
    m: int
    flags: str = ""


def chords(bar: int, text: str) -> list[Chord]:
    out: list[Chord] = []
    for b, cell in enumerate(text.split("|")):
        names = cell.split()
        for i, nm in enumerate(names):
            cut = 2 if len(nm) > 1 and nm[1] in "#b" else 1
            out.append(Chord((bar + b) * 4 + i * 4 / len(names), 4 / len(names), midi(nm[:cut] + "0") % 12, QUAL[nm[cut:]]))
    return out


def line(bar: int, text: str, shift: int = 0) -> list[Note]:
    """'E4:1 B4:.5 r:.5' with flags after the duration: > accent, . staccato, ~ slide in, f fall, s swell, k shake."""
    out: list[Note] = []
    beat = 0.0
    for b, cell in enumerate(text.split("|")):
        beat = 0.0
        for tok in cell.split():
            nm, rest = tok.split(":")
            num = rest.rstrip(">~fsk!")
            d = float(num)
            if nm != "r":
                out.append(Note((bar + b) * 4 + beat, d, midi(nm) + shift, rest[len(num):]))
            beat += d
        if abs(beat - 4) > 1e-6:
            raise ValueError(f"bar {b} has {beat} beats: {cell}")
    return out


# ------------------------------------------------------------ shared material (E minor)

A_CH = "Em7 | Em7 | C9 | B7 | Em7 | Em7 A7 | C9 B7 | Em7 B7#9"
A_1 = "E4:1> B4:.5 D5:1.5> C#5:.5 B4:.5 | r:.5 G4:.5 Bb4:.5> A4:.5 G4:.5 E4:1.5 | G4:1> C5:.5 E5:1.5> D5:.5 C5:.5 | r:.5 F#4:.5 A4:.5 B4:.5 C5:.5 D#5:1.5>"
A_END1 = "E4:1> B4:.5 D5:1.5> C#5:.5 B4:.5 | r:.5 G4:.5 Bb4:.5> A4:.5 B4:.5 E5:1.5> | G5:.5 E5:.5 D5:.5 Bb4:.5 A4:.5 D#5:.5 F#5:.5 A5:.5> | G5:1.5> r:2.5"
A_END2 = "E4:1> B4:.5 D5:1.5> C#5:.5 B4:.5 | r:.5 G4:.5 Bb4:.5> A4:.5 B4:.5 E5:1.5> | G5:.5> F#5:.5 E5:.5 D5:.5 C5:.5 B4:.5 A4:.5 F#4:.5 | E4:1.5> r:2.5"
A_CTR = "r:2 G4:1 A4:1 | D5:3 A4:1 | Bb4:2 G4:2 | r:1 A4:1 F#4:1 A4:1 | G4:2 F#4:2 | E4:1 G4:1 A4:1 C#5:1 | Bb4:2 A4:2 | G4:2 A4:2"
B_CH = "Am9 | D13 | Gmaj7 | Cmaj7 | F#m7b5 | B7b9 | Em7 A9 | F#m7b5 B7#9"
B_MEL = ("A4:1.5 C5:.5 E5:1.5> G5:.5 | F#5:2.5 E5:.5 D5:.5 C5:.5 | B4:1.5 D5:.5 F#5:1.5> A5:.5 | G5:2.5 F#5:.5 E5:.5 D5:.5 | "
         "C5:1 E5:.5 A5:1.5> G5:.5 E5:.5 | F#5:1 D#5:.5 C5:1.5> B4:.5 A4:.5 | G4:.5 B4:.5 E5:1.5> r:.5 C#5:.5 E5:.5 | A4:.5 C5:.5 E5:.5> r:.5 D#5:.5 F#5:.5 A5:.5> r:.5")
B_CTR = ("C4:2 B3:1 A3:1 | F#3:1 A3:1 C4:2 | B3:2 A3:1 F#3:1 | E3:1 G3:1 B3:2 | A3:2 C4:2 | D#4:1.5 C4:.5 B3:1 A3:1 | G3:2 C#4:2 | C4:2 B3:2")
C_CH = "Em7 | Em7 | Em7 | Em7 | Am7 | Am7 | Em7 | Em7 | C9 | B7#9 | Em7 | B7"
C_SOLO = ("r:.5 B4:.5 D5:.5 E5:.5 G5:1> E5:.5 D5:.5 | Bb4:.5> A4:.5 G4:.5 E4:.5 r:1 D4:.5 E4:.5 | G4:.5 A4:.5 Bb4:.5 B4:.5 D5:.5 E5:.5 D5:.5 B4:.5 | "
          "r:.5 G5:.5> F#5:.5 E5:.5 D5:.5 E5:1.5> | r:.5 E5:.5 G5:.5 A5:.5 C6:1> A5:.5 G5:.5 | E5:.5 Eb5:.5 D5:.5 C5:.5 A4:1 r:1 | "
          "r:.5 B4:.5 D5:.5 C#5:.5 E5:.5 D5:.5 G5:.5> E5:.5 | Bb5:.5> A5:.5 G5:.5 E5:.5 D5:1 B4:1 | C5:.5 E5:.5 G5:.5 Bb5:.5> A5:.5 G5:.5 E5:.5 D5:.5 | "
          "D#5:.5 F#5:.5 A5:.5 C6:.5> B5:.5 A5:.5 F#5:.5 D5:.5 | E5:1> r:.5 B4:.5 D5:1.5> C#5:.5 | B4:.5 r:.5 D#5:.5 F#5:.5 A5:.5> F#5:.5 D#5:.5 B4:.5")
D_CH = "Em7 | Gm7 | Bbm7 | B7#9"
E_CH = "Em | F7 | Em | F7 | Am7 | Em7 | C9 | B7"
E_LOW = "E3:2> B3:1 D4:1 | C4:3> A3:1 | B3:2> G3:1 B3:1 | A3:1.5 G3:.5 F3:2 | E3:2> C4:1 E4:1 | D4:3> B3:1 | C4:2 D4:1 E4:1 | F#4:2> D#4:1 B3:1"
E_HI = "E5:2 D5:1 B4:1 | C5:2 A4:1 F4:1 | E5:1 G5:1 F5:1 E5:1 | F5:2 C5:1 A4:1 | C5:1 E5:1 A5:2 | G5:2 B4:1 D5:1 | E5:1 D5:1 Bb4:1 G4:1 | A4:1 B4:1 D#5:1 F#5:1"


# ------------------------------------------------------------ the band

@dataclass
class Song:
    name: str
    spb: int  # samples per beat, integer so bars land on samples
    bars: int
    swing: float = 0.5
    tail: float = 0.0  # stings only
    ch: list[Chord] = field(default_factory=list)
    st: dict[str, Track] = field(default_factory=dict)
    dyn: list[tuple[float, float]] = field(default_factory=list)  # (bar, dB)
    count: int = 0

    @property
    def n(self) -> int:
        return self.bars * 4 * self.spb + int(self.tail * SR)

    def t(self, beat: float) -> float:
        b = np.floor(beat + 1e-9)
        f = beat - b
        s = self.swing
        f = f * 2 * s if f < 0.5 else s + (f - 0.5) * 2 * (1 - s)
        return float((b + f) * self.spb / SR)

    def r(self, stem: str) -> np.random.Generator:
        self.count += 1
        return rng(self.name, stem, self.count)

    def put(self, stem: str, t: float, x: F, g: float = 1.0, pan: float = 0.0) -> None:
        self.st.setdefault(stem, Track(self.n)).add(t, x, g, pan)

    def at(self, beat: float) -> Chord:
        for c in self.ch:
            if c.beat - 1e-6 <= beat < c.beat + c.dur - 1e-6:
                return c
        return self.ch[-1]

    def vel(self, nt: Note, base: float, r: np.random.Generator) -> float:
        v = base + 0.10 * (">" in nt.flags) + 0.05 * (nt.dur >= 1) - 0.05 * (nt.beat % 1 != 0 and nt.dur <= 0.5)
        return float(np.clip(v + r.normal(0, 0.025), 0.15, 1.0))

    # -- melodic instruments
    def guitar(self, notes: Iterable[Note], g: float = 1.0, style: str = "lead", octave: int = 0, stem: str = "gtr", pan: float = 0.0) -> None:
        for nt in notes:
            r = self.r(stem)
            t0 = self.t(nt.beat) + r.normal(0, 0.004)
            d = self.t(nt.beat + nt.dur) - self.t(nt.beat)
            m = nt.m + 12 * octave
            v = self.vel(nt, 0.72, r)
            if style == "trem":  # double picked sixteenths
                k = max(1, round(nt.dur * 4))
                for i in range(k):
                    vi = v * (1.0 if i == 0 else 0.80 if i % 2 == 0 else 0.68) * r.uniform(0.94, 1.04)
                    self.put(stem, t0 + d * i / k + r.normal(0, 0.002), pluck(m, d / k * 0.97, vi, r, bright=0.66, t60=1.8, pos=0.11, tail=0.06), g, pan)
            elif style == "chug":
                self.put(stem, t0, pluck(m, min(d, 0.11), v, r, bright=0.5, t60=0.5, damp=0.35, pos=0.12, tail=0.10), g, pan)
            else:
                sl = -1.0 if "~" in nt.flags or (nt.dur >= 1.5 and ">" in nt.flags) else 0.0
                self.put(stem, t0, pluck(m, d * 0.96, v, r, bright=0.62, t60=3.2, pos=0.14, slide=sl, slide_t=0.07,
                                         vib=0.16 if nt.dur >= 1 else 0.0, tail=0.2), g, pan)

    def strum(self, bar0: int, bars: int, pattern: str, g: float = 1.0, center: int = 57, stem: str = "gtr2", pan: float = 0.0, short: float = 0.13) -> None:
        """Pattern per bar in eighths: x short, X accented, o ring until next event."""
        for beat, kind, d in hits(bar0, bars, pattern):
            c = self.at(beat)
            r = self.r(stem)
            v = {"x": 0.55, "X": 0.8, "o": 0.7}[kind]
            up = (beat * 2) % 2 == 1
            notes = voice(c, 4, center, None)
            t0 = self.t(beat) + r.normal(0, 0.004)
            dur = self.t(beat + d) - self.t(beat) if kind == "o" else short
            for i, m in enumerate(reversed(notes) if up else notes):
                self.put(stem, t0 + i * (0.016 if kind == "o" else 0.006), pluck(m, dur, v * r.uniform(0.85, 1), r, bright=0.55, t60=2.6 if kind == "o" else 1.0, pos=0.13, tail=0.12), g, pan)

    def horns(self, notes: Iterable[Note], kind: str = "tpt", g: float = 1.0, players: int = 2, stem: str = "hi", pan: float = 0.25, base: float = 0.78,
              style: str = "", spread: float = 0.16) -> None:
        for nt in notes:
            d = self.t(nt.beat + nt.dur) - self.t(nt.beat)
            sty = style or ("fall" if "f" in nt.flags else "swell" if "s" in nt.flags else "shake" if "k" in nt.flags else "stab" if d < 0.24 else "sus")
            for p in range(players):
                r = self.r(stem)
                v = self.vel(nt, base, r)
                dd = d * (0.80 if sty == "stab" else 0.93)
                x = brass(nt.m + r.normal(0, 0.03), dd, v, r, kind, sty, vib=0.2 if d > 0.5 else 0.05)
                self.put(stem, self.t(nt.beat) + r.normal(0.002 * p, 0.005), x, g / np.sqrt(players), pan + spread * (p - (players - 1) / 2) * 2)

    def block(self, notes: list[Note], g: float = 1.0, base: float = 0.78, low: bool = True) -> None:
        """Melody harmonised for a brass section: two trumpets above, two trombones filling the chord below."""
        tops: list[Note] = []
        seconds: list[Note] = []
        thirds: list[Note] = []
        fourths: list[Note] = []
        for nt in notes:
            under = [m for m in range(nt.m - 3, nt.m - 22, -1) if m % 12 in self.at(nt.beat).pcs]
            tops.append(nt)
            seconds.append(Note(nt.beat, nt.dur, under[0], nt.flags))
            thirds.append(Note(nt.beat, nt.dur, under[1] if under[1] < 72 else under[1] - 12, nt.flags))
            fourths.append(Note(nt.beat, nt.dur, under[2] - (12 if under[2] > 62 else 0), nt.flags))
        self.horns(tops, "tpt", g, 2, "hi", 0.28, base)
        self.horns(seconds, "tpt", g * 0.62, 1, "hi", 0.42, base)
        if low:
            self.horns(thirds, "tbn", g * 0.72, 1, "lo", -0.25, base)
            self.horns(fourths, "tbn", g * 0.68, 1, "lo", -0.42, base)

    def stabs(self, bar0: int, bars: int, pattern: str, g: float = 1.0, top: int = 72, low: bool = True, base: float = 0.8) -> None:
        prev: tuple[int, ...] | None = None
        for beat, kind, d in hits(bar0, bars, pattern):
            c = self.at(beat)
            prev = voice(c, 4, top - 6, prev)
            dd = 0.42 if kind != "o" else d
            fl = ">" if kind == "X" else ""
            hi = [Note(beat, dd, m, fl) for m in prev]
            sty = "stab" if kind != "o" else "swell"
            self.horns(hi[2:], "tpt", g, 1, "hi", 0.3, base, sty)
            if low:
                self.horns(hi[:2], "tbn", g * 0.85, 1, "lo", -0.3, base, sty)
                self.horns([Note(beat, dd, 36 + (c.root + 0) % 12 if (c.root % 12) >= 4 else 48 + c.root, fl)], "btb", g * 0.8, 1, "lo", -0.1, base, sty)

    def muted(self, notes: Iterable[Note], g: float = 1.0, wah: bool = True, pan: float = 0.3) -> None:
        """Harmon-muted trumpet: narrow nasal body, with the hand opening through the note."""
        for nt in notes:
            r = self.r("mute")
            d = self.t(nt.beat + nt.dur) - self.t(nt.beat)
            x = brass(nt.m, d * 0.92, self.vel(nt, 0.62, r), r, "tpt", "sus" if d > 0.24 else "stab", vib=0.28, scoop=0.7)
            t = np.arange(len(x)) / SR
            shut = eqp(x, band("hp", 420), band("pk", 1750, 2.2, 9), band("lp", 3400))
            opened = eqp(x, band("hp", 300), band("pk", 1000, 1.4, 6), band("lp", 5200))
            w = np.sin(np.pi * np.clip(t / max(d, 0.05), 0, 1)) ** 1.5 if wah and d > 0.3 else np.full(len(t), 0.25)
            self.put("mute", self.t(nt.beat) + r.normal(0.006, 0.005), shut * (1 - w) * 0.8 + opened * w * 0.7, g, pan)

    def vibe(self, notes: Iterable[Note], g: float = 1.0, base: float = 0.66, hard: float = 0.45, octave: int = 0) -> None:
        for nt in notes:
            r = self.r("vib")
            d = self.t(nt.beat + nt.dur) - self.t(nt.beat)
            self.put("vib", self.t(nt.beat) + r.normal(0.001, 0.005), vibes(nt.m + 12 * octave, d, self.vel(nt, base, r), r, hard), g, (nt.m - 72) / 40 - 0.15)

    def comp(self, inst: str, bar0: int, bars: int, pattern: str, g: float = 1.0, center: int = 64, n: int = 3, bars_reg: str = "838000000") -> None:
        prev: tuple[int, ...] | None = None
        for beat, kind, d in hits(bar0, bars, pattern):
            c = self.at(beat)
            prev = voice(c, n, center, prev)
            dur = self.t(beat + (d if kind == "o" else 0.45)) - self.t(beat)
            for m in prev:
                r = self.r(inst)
                v = {"x": 0.5, "X": 0.72, "o": 0.6}[kind]
                t0 = self.t(beat) + r.normal(0.002, 0.004)
                if inst == "vib":
                    self.put("vib", t0, vibes(m, dur, v, r, 0.3), g, (m - 72) / 40 - 0.15)
                else:
                    self.put("org", t0, organ(m, dur * 0.97, v, r, bars_reg, 0.5 if kind != "o" else 0.15), g)

    def org_line(self, notes: Iterable[Note], g: float = 1.0, reg: str = "888000008", perc: float = 0.5) -> None:
        for nt in notes:
            r = self.r("org")
            d = self.t(nt.beat + nt.dur) - self.t(nt.beat)
            self.put("org", self.t(nt.beat) + r.normal(0, 0.003), organ(nt.m, d * 0.92, self.vel(nt, 0.8, r), r, reg, perc), g)

    def bass(self, notes: Iterable[Note], g: float = 1.0, pick: float = 0.25, base: float = 0.78, legato: float = 0.92) -> None:
        for nt in notes:
            r = self.r("bass")
            d = self.t(nt.beat + nt.dur) - self.t(nt.beat)
            self.put("bass", self.t(nt.beat) + r.normal(0.001, 0.0035), bass_note(nt.m, d * legato, self.vel(nt, base, r), r, pick, -1.0 if "~" in nt.flags else 0.0), g)

    # -- drums
    def drums(self, bar0: int, bars: int, pats: dict[str, str], g: float = 1.0) -> None:
        """Sixteenth grids, digits 1-4 are velocity layers. A pattern longer than a bar cycles."""
        for name, pat in pats.items():
            p = pat.replace(" ", "")
            if len(p) % 16:
                raise ValueError(f"{name}: {len(p)} steps")
            for s in range(bars * 16):
                c = p[s % len(p)]
                if c in ".-":
                    continue
                self.hit(name, bar0 * 4 + s / 4, int(c), g)

    def hit(self, name: str, beat: float, v: int, g: float = 1.0) -> None:
        r = self.r(name)
        stem, lvl, pan = KIT[name if not name.startswith("timp") else "timp"]
        jit = 0.0022 if stem == "kit" else 0.004
        self.put(stem, self.t(beat) + r.normal(0, jit), drum(name, v - 1, int(r.integers(0, 6))), g * lvl * r.uniform(0.9, 1.06), pan)

    def roll(self, name: str, beat0: float, beats: float, v0: float, v1: float, div: int = 8, g: float = 1.0) -> None:
        k = int(beats * div)
        for i in range(k):
            u = i / k
            v = v0 + (v1 - v0) * u
            r = self.r(name)
            stem, lvl, pan = KIT[name if not name.startswith("timp") else "timp"]
            self.put(stem, self.t(beat0) + (self.t(beat0 + beats) - self.t(beat0)) * u + r.normal(0, 0.002),
                     drum(name, int(np.clip(v * 4, 0, 3)), int(r.integers(0, 6))), g * lvl * (0.4 + 0.6 * v) * r.uniform(0.85, 1.05), pan)


KIT = {"kick": ("kit", 0.95, 0.0), "snare": ("kit", 0.72, 0.05), "rim": ("kit", 0.35, -0.1), "brush": ("kit", 0.40, 0.05), "tomh": ("kit", 0.68, -0.35),
       "tomm": ("kit", 0.72, 0.05), "toml": ("kit", 0.82, 0.4), "hat": ("cym", 0.36, 0.38), "hatp": ("cym", 0.30, 0.38), "hato": ("cym", 0.36, 0.38),
       "ride": ("cym", 0.42, -0.42), "ridebell": ("cym", 0.44, -0.42), "crash": ("cym", 0.62, -0.2), "bongoh": ("perc", 0.62, 0.42), "bongol": ("perc", 0.66, 0.24),
       "bslap": ("perc", 0.6, 0.42), "congah": ("perc", 0.6, -0.35), "congal": ("perc", 0.66, -0.45), "shaker": ("perc", 0.26, -0.55), "tamb": ("perc", 0.26, 0.6),
       "snap": ("perc", 0.75, -0.12), "cowbell": ("perc", 0.3, 0.5), "timp": ("timp", 0.9, -0.15)}


def hits(bar0: int, bars: int, pattern: str) -> list[tuple[float, str, float]]:
    p = pattern.replace(" ", "")
    ev = [(bar0 * 4 + s / 2, p[s % len(p)]) for s in range(bars * 8) if p[s % len(p)] not in ".-"]
    end = (bar0 + bars) * 4
    return [(b, k, (ev[i + 1][0] if i + 1 < len(ev) else end) - b) for i, (b, k) in enumerate(ev)]


def voice(c: Chord, n: int, center: int, prev: tuple[int, ...] | None) -> tuple[int, ...]:
    """Guide tones first, then colour. Picks the octave placement that moves least from prev and stays near center."""
    order = [c.ivs[1], c.ivs[3] if len(c.ivs) > 3 else 0, c.ivs[4] if len(c.ivs) > 4 else c.ivs[2], c.ivs[2] if len(c.ivs) > 4 else 0]
    pcs = [(c.root + i) % 12 for i in order[:n]]
    best: tuple[float, tuple[int, ...]] = (1e9, ())
    for combo in itertools.product(*[[m for m in range(center - 11, center + 12) if m % 12 == pc] for pc in pcs]):
        s = tuple(sorted(combo))
        gaps = [b - a for a, b in zip(s, s[1:])]
        cost = sum(3.0 for q in gaps if q < 2) + 0.6 * max(0, s[-1] - s[0] - 15) + 0.35 * abs(sum(s) / n - center)
        if prev and len(prev) == n:
            cost += 0.5 * sum(abs(a - b) for a, b in zip(s, prev))
        if cost < best[0]:
            best = (cost, s)
    return best[1]


def riff(cs: list[Chord], lo: int = 28, oct_pump: bool = False) -> list[Note]:
    """Bass hook built from the motif shape: root, fifth, seventh, sixth, fifth, third."""
    out: list[Note] = []
    for c in cs:
        root = lo + (c.root - lo) % 12
        iv = c.ivs
        fifth, third = iv[2] if len(iv) > 2 and iv[2] < 9 else 7, iv[1]
        sev = next((i for i in iv if i in (10, 11)), 10)
        six = 9 if sev == 10 and fifth == 7 else fifth + 1
        if c.dur >= 4:
            seq = ((0, 0.9, 0, ">"), (1, 0.45, fifth, ""), (1.5, 0.95, sev, ">"), (2.5, 0.45, six, ""), (3, 0.45, fifth, ""), (3.5, 0.45, third, ""))
        else:
            seq = ((0, 0.9, 0, ">"), (1, 0.45, fifth, ""), (1.5, 0.45, third, ""))
        for b, d, i, fl in seq:
            m = root + i
            out.append(Note(c.beat + b, d, m if m < lo + 19 else m - 12, fl))
            if oct_pump and d > 0.8:
                out.append(Note(c.beat + b + 0.5, 0.42, m + 12 if m + 12 < lo + 24 else m, ""))
    return out


def walk(cs: list[Chord], seed: int, lo: int = 28, hi: int = 50, first: int | None = None) -> list[Note]:
    """Quarter-note walking bass: root on the change, chord or scale steps, chromatic approach into the next root."""
    r = rng("walk", seed)
    out: list[Note] = []
    cur = first or lo + (cs[0].root - lo) % 12
    direction = 1
    for i, c in enumerate(cs):
        nxt = cs[(i + 1) % len(cs)]
        beats = int(c.dur)
        opts = [m for m in range(lo, hi + 1) if m % 12 == c.root]
        cur = min(opts, key=lambda m: abs(m - cur))
        if cur > hi - 6:
            direction = -1
        if cur < lo + 6:
            direction = 1
        out.append(Note(c.beat, 1, cur, ">"))
        target = min((m for m in range(lo, hi + 1) if m % 12 == nxt.root), key=lambda m: abs(m - (cur + 4 * direction)))
        for b in range(1, beats):
            if b == beats - 1:
                step = target + (1 if (cur > target or r.random() < 0.3) else -1)
                cur = step if lo - 1 <= step else target + 1
            else:
                tones = sorted(m for m in range(lo, hi + 1) if m % 12 in c.pcs and m != cur)
                ahead = [m for m in tones if (m - cur) * direction > 0 and abs(m - cur) <= 5]
                cur = (min(ahead, key=lambda m: abs(m - cur)) if r.random() < 0.75 else ahead[-1 if direction > 0 else 0]) if ahead else min(tones, key=lambda m: abs(m - cur))
            out.append(Note(c.beat + b, 1, cur, ""))
        if beats == 4 and r.random() < 0.4:  # skip note
            last = out[-1]
            out[-1] = Note(last.beat, 0.5, last.m, "")
            out.append(Note(last.beat + 0.5, 0.45, last.m if r.random() < 0.5 else out[-2].m, ""))
    return out


def shift(notes: Iterable[Note], semis: int = 0, bars: float = 0, scale: float = 1.0) -> list[Note]:
    ns = list(notes)
    b0 = ns[0].beat // 4 * 4 if ns else 0
    return [Note(b0 + (x.beat - b0) * scale + bars * 4, x.dur * scale, x.m + semis, x.flags) for x in ns]


# ------------------------------------------------------------ mixdown

Mix = dict[str, tuple[float, float, float]]  # stem -> (loudness LUFS, room send dB, width)


def amp_guitar(x: F, tremolo: float, drive: float) -> F:
    n = x.shape[-1]
    x = eq(x, band("hp", 95), band("pk", 2900, 1.3, 5), band("lp", 5200))
    x = x / (np.sqrt((x**2).mean()) * 5 + 1e-9)
    x = np.tanh(drive * x + 0.06) - np.tanh(0.06)
    x = eq(x, band("hp", 110), band("pk", 420, 0.9, -2.5), band("pk", 2100, 0.9, 2), band("lp", 5000), band("lp", 7000))
    if tremolo:
        cyc = round(6.25 * n / SR)
        lfo = 0.5 + 0.5 * np.sin(2 * np.pi * cyc * np.arange(n) / n)
        x = x * (1 - tremolo * lfo)
    wet = convolve_circ(x, spring_ir())
    return np.asarray(x + wet * np.sqrt((x**2).mean() / ((wet**2).mean() + 1e-12)) * 0.42)


def process(stem: str, x: F) -> F:
    n = x.shape[-1]
    if stem == "gtr":
        return amp_guitar(x, 0.0, 1.7)
    if stem == "gtr2":
        return amp_guitar(x, 0.55, 1.2)
    if stem == "bass":
        x = compress(x / (np.sqrt((x**2).mean()) * 4 + 1e-9), -14, 3, 90)
        return eq(np.tanh(1.3 * x), band("hp", 38), band("ls", 75, 0.7, -3), band("pk", 260, 0.9, -2), band("pk", 850, 0.8, 5), band("lp", 4800))
    if stem == "kit":
        y = x / (np.abs(x).max() + 1e-9)
        crushed = compress(np.tanh(2.2 * y), -22, 5, 30)
        return eq(y + 0.35 * crushed, band("hp", 42), band("ls", 75, 0.7, -2), band("pk", 380, 0.9, -2.5), band("hs", 5000, 0.7, 3))
    if stem == "org":
        m = x.mean(axis=0)
        m = m / (np.sqrt((m**2).mean()) * 3.5 + 1e-9)
        m = eq(np.tanh(1.6 * m + 0.1) - np.tanh(0.1), band("hp", 90), band("pk", 900, 0.8, 1.5), band("lp", 5500))
        return leslie(m, 6.4)
    if stem == "vib":
        cyc = round(4.6 * n / SR)
        ph = 2 * np.pi * cyc * np.arange(n) / n
        return x * np.stack([1 - 0.30 * (0.5 + 0.5 * np.sin(ph)), 1 - 0.30 * (0.5 + 0.5 * np.sin(ph + 1.2))])
    if stem in ("hi", "lo"):
        y = x / (np.sqrt((x**2).mean()) * 7 + 1e-9)
        cut = band("pk", 3000, 0.8, -2.5) if stem == "hi" else band("pk", 350, 0.9, -1.5)
        return eq(np.tanh(y), band("hp", 150 if stem == "hi" else 48), cut, band("lp", 9000))
    if stem == "cym":
        return eq(x, band("hp", 320), band("pk", 3500, 0.7, -2), band("hs", 9000, 0.7, -1))
    return x


STEMS: dict[str, F] = {}  # processed stems of the last mix, for the balance report


def mixdown(s: Song, mix: Mix, target: float = -16.0, loop: bool = True, air: float = 0.0) -> F:
    STEMS.clear()
    bus = np.zeros((2, s.n))
    send = np.zeros((2, s.n))
    for name, tr in s.st.items():
        level, room, width = mix[name]
        y = process(name, tr.buf)
        mid, side = (y[0] + y[1]) / 2, (y[0] - y[1]) / 2 * width
        y = np.stack([mid + side, mid - side])
        y = y * db(level - lufs(y))
        STEMS[name] = y
        bus += y
        send += y * db(room)
    wet = convolve_circ(send, room_ir())
    bus += wet
    bus = eq(bus, band("hp", 30), band("hs", 2400, 0.6, air))
    bus *= db(-16 - lufs(bus))
    bus = compress(bus, -15, 1.5, 150)
    if s.dyn:  # section dynamics, glided over a bar, circular for loops
        at = np.array([b for b, _ in s.dyn]) * 4 * s.spb
        g = np.interp(np.arange(s.n), at, [v for _, v in s.dyn], period=s.n if loop else None)
        bus *= 10 ** (g / 20)
    bus *= db(-16 - lufs(bus))
    bus = np.tanh(bus * 0.8) / 0.8
    if not loop:
        k = int(1.0 * SR)
        bus[:, -k:] *= np.cos(np.linspace(0, np.pi / 2, k)) ** 1.5
    for _ in range(4):
        bus *= db(target - lufs(bus))
        bus = limit(bus, -1.6)
    return np.asarray(bus - bus.mean(axis=1, keepdims=True))


# ------------------------------------------------------------ run: 150 BPM, E minor, 64 bars

A1, A2, B1, A3, C1, D1, E1, A4 = 0, 8, 16, 24, 32, 44, 48, 56


def run_song(name: str) -> Song:
    s = Song(name, 17640, 64)
    s.dyn = [(0, -1.2), (7.9, -0.8), (8, 0), (15.9, 0), (16, -1), (23, 0), (24, 0.6), (31.9, 0.6), (32, -1), (40, 0), (43.9, 0), (44, 0.5), (47.9, 0.5), (48, -3), (52, -2), (55.8, 1), (56, 1.2), (63.5, 1)]
    for bar, text in ((A1, A_CH), (A2, A_CH), (B1, B_CH), (A3, A_CH), (C1, C_CH), (D1, D_CH), (E1, E_CH), (A4, A_CH)):
        s.ch += chords(bar, text)
    return s


def span(s: Song, bar: int, n: int) -> list[Chord]:
    return [c for c in s.ch if bar * 4 <= c.beat < (bar + n) * 4]



def run_splash() -> F:
    s = run_song("run_splash")
    # bass: hook in the A sections, walking elsewhere
    for bar in (A1, A2, A3, A4):
        s.bass(riff(span(s, bar, 8)))
    s.bass(walk(span(s, B1, 8), 3))
    s.bass(walk(span(s, C1, 12), 5))
    s.bass(line(D1, "E1:.5> r:1 E1:.5> r:1 E1:.5> r:.5 | G1:.5> r:1 G1:.5> r:1 G1:.5> r:.5 | Bb1:.5> r:1 Bb1:.5> r:1 Bb1:.5> r:.5 | B1:.5> r:1 B1:.5> B1:.5 A1:.5 F#1:.5 D#1:.5"))
    s.bass(line(E1, "E1:1.5> E1:.5 B1:1 E2:1 | F1:1.5> F1:.5 C2:1 F2:1 | E1:1.5> E1:.5 B1:1 G1:1 | F1:1.5> F1:.5 C2:1 A1:1 | A1:1.5> A1:.5 E2:1 G2:1 | E2:1.5> D2:.5 B1:1 G1:1 | C2:1.5> C2:.5 G1:1 Bb1:1 | B1:1 A1:1 F#1:1 D#1:1"))
    # hand percussion
    bon = {"bongoh": "3.1...2.3.1.2.1. 3.1...2.3..12.21", "bongol": "...2..1...2...2. ...2..1.1.2...2.", "shaker": "2.1.3.1.2.1.3.1."}
    s.drums(0, 44, bon)
    s.drums(E1, 16, bon)
    s.drums(0, 64, {"congal": "..........2.2..."})
    for b in (7, 15, 23, 31, 43, 63):
        s.drums(b, 1, {"bongoh": "........3.323.33", "bongol": "............2.3."}, 0.8)
    s.drums(D1, 4, {"bongoh": "4.2.3.23..233.2. 3.332.3.2.33.2.3 4.2233.2.3.2333. 33.33.33.4343434", "bongol": "..3...2...3...3. ..2...3...2...3. ..3....3....2..3 ..2..3..2...2.2.",
                         "snap": "3.....3.....3..."})
    # soft kit: ride and rim, opens in the bridge
    soft = {"kick": "2.........2.....", "rim": "....2.......2...", "hatp": "....2.......2..."}
    ride = {"ride": "2...2.1.2...2.1.", "hatp": "....2.......2...", "kick": "1.......1.1.....", "brush": "....2..1....2..."}
    for bar in (A1, A2):
        s.drums(bar, 8, soft)
    s.drums(A2, 8, {"ride": "2...1...2...1.1."})
    s.drums(B1, 8, ride)
    s.drums(A3, 8, soft | {"ride": "2...1...2...1.1."})
    s.drums(C1, 12, ride)
    s.drums(E1, 8, {"kick": "2.....2.........", "rim": "........2.......", "tamb": "....2.......2..."})
    s.drums(A4, 8, ride | {"rim": "....2.......2..."})
    for b in (B1, C1, A4):
        s.hit("crash", b * 4, 1, 0.7)
    # vibes carry the tune
    s.vibe(line(A1, A_1) + line(A1 + 4, A_END1))
    s.comp("vib", A2, 8, "..x..x..x..x....", 0.7, 67)
    s.vibe(line(B1, B_MEL), 1.2, 0.7)
    s.comp("vib", B1, 8, "o.......", 0.5, 60)
    s.vibe([x for x in line(A3, A_1) + line(A3 + 4, A_END2) if (x.beat // 4) % 2 == 0])
    s.vibe(line(C1, C_SOLO), 1.05)
    s.comp("vib", D1, 4, "X..X..X.", 0.9, 67, 4)
    s.comp("vib", E1, 8, "o...o...", 0.55, 67)
    s.vibe(line(A4, A_1) + line(A4 + 4, A_END2), base=0.72)
    s.vibe(line(A1 + 7, "r:2 B5:.5 G5:.5 E5:.5 D5:.5"), 0.7)
    # clean guitar: a tremolo chord now and then, the tune in A', low twang in E
    s.strum(A1, 8, "o....... ........", 0.8)
    s.guitar(line(A2, A_1) + line(A2 + 4, A_END2))
    s.strum(B1, 8, "..x...x. ..x..x..", 0.8, 60)
    s.strum(A3, 8, "o....... ........", 0.8)
    s.strum(C1, 12, "..x..... ..x...x.", 0.7, 60)
    s.guitar(line(E1, E_LOW), 1.1)
    s.guitar(line(A4, A_1) + line(A4 + 4, A_END2), 0.8)
    # muted trumpet answers and counter-line
    s.muted(line(A1 + 3, "r:2 r:.5 B4:.5 D5:.5 B4:.5") + line(A1 + 7, "r:1.5 E5:.5> D5:.5 B4:.5 Bb4:.5 A4:.5"), 0.8)
    s.muted(line(A2, A_CTR), 0.75)
    s.muted([x for x in line(A3, A_1) + line(A3 + 4, A_END2) if (x.beat // 4) % 2 == 1])
    s.muted(line(E1 + 4, "r:1 E5:1 C5:1 A4:1 | B4:2 D5:2 | E5:2 D5:1 Bb4:1 | A4:2 F#5:2>"), 0.7)
    s.muted(line(A4, A_CTR), 0.8)
    # organ pad, very low in the mix
    s.comp("org", A2, 8, "o.......", 0.6, 62, 3, "006040000")
    s.comp("org", B1, 8, "o.......", 0.8, 62, 3, "006040000")
    s.comp("org", C1, 12, ".x..x... .x..x.x.", 0.8, 64)
    s.comp("org", E1, 8, "o.......", 1.0, 60, 3, "806040002")
    s.comp("org", A4, 8, "o.......", 0.7, 62, 3, "006040002")
    return mixdown(s, {"bass": (-20.5, -30, 1), "perc": (-24.5, -15, 1), "kit": (-24.5, -15, 1), "cym": (-29.5, -18, 1), "vib": (-20, -12, 1.1),
                       "gtr": (-22, -20, 0.6), "gtr2": (-25, -16, 1), "mute": (-24, -11, 1), "org": (-29, -16, 1)}, air=3)


SURF = {"kick": "4.......3.4.....", "snare": "....4..13...4.1.", "hat": "3.2.3.2.3.2.3.2."}
DRIVE = {"kick": "4.....3.4.....2.", "snare": "....4..1.1..4..1", "ride": "4.2.3.2.4.2.3.2.", "hatp": "....2.......2..."}
FILLS = ({"snare": "....4.......3344", "tomh": "........33......", "tomm": "..........33....", "kick": "4.......3...4..."},
         {"snare": "4..4..4.3333....", "tomm": "............44..", "toml": "..............44", "kick": "4.......4.......", "hat": "................"},
         {"snare": "3333............", "tomh": "....3344........", "tomm": "........3344....", "toml": "............4444", "kick": "4...4...4...4..."})


def groove(s: Song, bar: int, n: int, pat: dict[str, str], fill: int | None, crash: bool = True, fill_every: int = 8) -> None:
    for b in range(bar, bar + n):
        last = (b - bar) % fill_every == fill_every - 1
        if last and fill is not None:
            s.drums(b, 1, FILLS[(fill + (b - bar) // fill_every) % 3])
        else:
            s.drums(b, 1, pat)
        if (b - bar) % 4 == 3 and not last:
            s.drums(b, 1, {"hato": "..............3."})
    if crash:
        s.hit("crash", bar * 4, 4)


def eighths(cs: list[Chord], lo: int = 28) -> list[Note]:
    """Driving picked eighths with an octave kick and a push into the next chord."""
    out: list[Note] = []
    for i, c in enumerate(cs):
        root = lo + (c.root - lo) % 12
        nxt = lo + (cs[(i + 1) % len(cs)].root - lo) % 12
        k = int(c.dur * 2)
        sev = next((q for q in c.ivs if q in (9, 10, 11)), 7)
        pat = [0, 0, 12, 0, 0, sev, 7 if 7 in c.ivs else 6, c.ivs[1]] if k == 8 else [0, 0, 12, sev]
        for j, q in enumerate(pat):
            m = root + q
            if j == k - 1:
                m = nxt - 1 if nxt - 1 >= lo - 1 else nxt + 1
            out.append(Note(c.beat + j / 2, 0.5, m, ">" if j in (0, 3) else ""))
    return out


def run_tight() -> F:
    s = run_song("run_tight")
    for bar in (A1, A3):
        s.bass(riff(span(s, bar, 8), oct_pump=True), pick=0.7, base=0.84)
    for bar in (A2, A4):
        s.bass(eighths(span(s, bar, 8)), pick=0.75, base=0.82, legato=0.85)
    s.bass(walk(span(s, B1, 8), 3), pick=0.55, base=0.86)
    s.bass(eighths(span(s, C1, 12)), pick=0.75, base=0.8, legato=0.85)
    s.bass(line(D1, "E1:.5> r:1 E1:.5> r:1 E1:.5> r:.5 | G1:.5> r:1 G1:.5> r:1 G1:.5> r:.5 | Bb1:.5> r:1 Bb1:.5> r:1 Bb1:.5> r:.5 | B1:.5> r:1 B1:.5> B1:.5 A1:.5 F#1:.5 D#1:.5"), pick=0.8, base=0.9)
    s.bass(eighths(span(s, E1, 8)), pick=0.75, base=0.8, legato=0.85)
    # kit
    groove(s, A1, 8, SURF, 0)
    groove(s, A2, 8, SURF, 1)
    groove(s, B1, 8, DRIVE, 0)
    groove(s, A3, 8, SURF, 2)
    groove(s, C1, 12, DRIVE, 1, fill_every=12)
    for i, f in enumerate(("..23.33...33....", "....2233..3333..", "..3333..3344....", "................")):
        s.drums(D1 + i, 1, {"kick": "4.....4.....4...", "crash": "4..............." if i % 2 == 0 else "................", "snare": "4.....4.....4...", ("tomh", "tomm", "toml", "tomh")[i]: f})
    s.drums(D1 + 3, 1, {"snare": "........33334444", "toml": "........2.2.3.3."})
    s.drums(E1, 7, {"kick": "4...3...4...3...", "toml": "3.2.2.3.2.2.3.2.", "tomm": "......2.......32", "tamb": "2.2.3.2.2.2.3.2."})
    s.hit("crash", E1 * 4, 4)
    s.roll("snare", (E1 + 4) * 4, 12, 0.10, 0.55, 4, 0.8)
    s.roll("snare", (E1 + 7) * 4, 4, 0.55, 1.0, 4)
    s.drums(E1 + 7, 1, {"kick": "4...4...4.4.4444"})
    groove(s, A4, 8, {k: v for k, v in SURF.items() if k != "hat"} | {"ride": "4.2.4.2.4.2.4.2.", "tamb": "2.2.3.2.2.2.3.2."}, 2)
    s.hit("crash", (A4 + 4) * 4, 3)
    # bongos keep their thread so the two mixes share a pulse
    s.drums(0, 44, {"bongoh": "3.1...2.3.1.2.1. 3.1...2.3..12.21", "bongol": "...2..1...2...2. ...2..1.1.2...2."}, 0.8)
    s.drums(E1, 16, {"bongoh": "3.1...2.3.1.2.1. 3.1...2.3..12.21", "bongol": "...2..1...2...2. ...2..1.1.2...2."}, 0.8)
    # guitar
    s.guitar(line(A1, A_1) + line(A1 + 4, A_END1), 1.0)
    chug = [Note(c.beat + j / 2, 0.5, 40 + (c.root - 40) % 12, ">" if j % 3 == 0 else "") for c in span(s, A2, 8) + span(s, A4, 8) for j in range(int(c.dur * 2))]
    s.guitar(chug, 0.75, "chug")
    s.strum(B1, 8, "..X..xX.", 0.9, 60, short=0.10)
    s.guitar(line(A3, A_1) + line(A3 + 4, A_END2), 0.85)
    s.guitar(line(C1, C_SOLO), 1.05)
    s.strum(C1, 12, "..X...X.", 0.8, 60, short=0.10)
    s.guitar(line(D1 + 3, "r:2 A4:.5 F#5:.5 D#5:.5 A5:.5"), 0.9)
    s.guitar(line(E1, E_HI), 0.9, "trem")
    s.guitar(line(A4, A_1) + line(A4 + 4, A_END2), 0.8, octave=1)
    # brass
    s.stabs(A1, 7, "...X.... ...X..X.", 0.9)
    s.block(line(A1 + 7, "r:1.5 B4:.5> D5:.5 E5:.5> r:.5 F#5:.5>"), 1.0)
    s.block(line(A2, A_1) + line(A2 + 4, A_END2), 1.0)
    s.stabs(A2 + 7, 1, ".....XX.", 1.0, 74)
    s.horns(line(B1, B_CTR), "tbn", 0.72, 3, "lo", -0.2, 0.74)
    s.horns(line(B1, B_MEL), "tpt", 1.2, 3, "hi", 0.22, 0.76)
    s.block([x for x in line(A3, A_1) + line(A3 + 4, A_END2)], 1.0, 0.84)
    s.horns(line(A3, A_CTR, -12), "tbn", 0.9, 2, "lo", -0.3, 0.8)
    s.stabs(C1, 4, "........ ....X.X.", 0.8)
    s.stabs(C1 + 4, 4, "...X.... .X..X...", 0.85)
    s.stabs(C1 + 8, 2, "o......X", 0.8)
    s.stabs(C1 + 10, 2, "X..X.... X..X..X.", 0.95)
    s.stabs(D1, 3, "X..X..X.", 1.15, 74, base=0.95)
    s.stabs(D1 + 3, 1, "X..X....", 1.2, 79, base=0.98)
    s.horns(line(E1, E_LOW, -12) + line(E1, E_LOW), "tbn", 1.05, 2, "lo", -0.2, 0.85)
    s.horns(line(E1 + 4, "r:2 A4:2s | B4:4s | C5:2 Bb4:2 | A4:1 B4:1 D#5:2s"), "tpt", 0.75, 2, "hi", 0.3, 0.7)
    s.block(line(A4, A_1.replace("D5:1.5>", "D5:1.5>k", 1)) + line(A4 + 4, A_END2.replace("E4:1.5>", "E5:1.5>f")), 1.0, 0.88)
    s.horns(line(A4, A_CTR, -12), "tbn", 0.9, 2, "lo", -0.3, 0.82)
    # organ
    s.comp("org", A1, 8, "..x..x..", 0.8, 64, 3, "888000000")
    s.comp("org", A2, 8, ".x.x..x.", 0.8, 64, 3, "888000000")
    s.comp("org", B1, 8, "o.......", 0.9, 62, 3, "888400004")
    s.comp("org", A3, 8, "..x..x..", 0.9, 66, 3, "888000004")
    s.comp("org", C1, 12, "x..x..x.", 0.8, 64, 3, "888000000")
    s.comp("org", E1, 8, "o.......", 1.0, 62, 4, "888600006")
    s.comp("org", A4, 8, "o.......", 0.9, 66, 4, "888400006")
    return mixdown(s, {"bass": (-20.5, -30, 1), "perc": (-28, -18, 1), "kit": (-19.5, -16, 1), "cym": (-28, -20, 1), "gtr": (-22, -20, 0.6), "gtr2": (-26, -18, 1),
                       "hi": (-20.5, -13, 1), "lo": (-21.5, -14, 1), "org": (-27.5, -17, 1)})


# ------------------------------------------------------------ menu: 112.5 BPM swing, E minor, 48 bars

VAMP = "Em7 | Em7 A7 | Em7 | C9 B7"
MC_CH = "Em7 | Em7 | Em7 | Em7 | Am7 | Am7 | C9 | B7#9"


def menu() -> F:
    s = Song("menu", 23520, 48, 0.63)
    va, a1, a2, b1, vb, c1, a3 = 0, 4, 12, 20, 28, 32, 40
    s.dyn = [(0, -3.5), (3.9, -2.5), (4, -1), (11.9, -0.5), (12, 0.8), (19.9, 0.8), (20, -1), (27.5, 0), (28, -3.5), (31.9, -2), (32, -2), (37, -1.5), (39.9, 1), (40, 1.3), (47.5, 1)]
    for bar, text in ((va, VAMP), (a1, A_CH), (a2, A_CH), (b1, B_CH), (vb, VAMP), (c1, MC_CH), (a3, A_CH)):
        s.ch += chords(bar, text)
    for bar, n in ((va, 4), (a1, 8), (vb, 4)):
        s.bass(riff(span(s, bar, n)))
    for bar, n, sd in ((a2, 8, 11), (b1, 8, 12), (c1, 8, 13), (a3, 8, 17)):
        s.bass(walk(span(s, bar, n), sd))
    # percussion
    s.drums(0, 48, {"snap": "....3.......3...", "bongoh": "2...1.2.2...1.2. 2...1.2...2.1.2.", "bongol": "......1.....2... ..2.........2..."})
    s.drums(a1, 24, {"shaker": "2.1.2.1.2.1.2.1."}, 0.8)
    swing = {"ride": "3...3.2.3...3.2.", "hatp": "....3.......3...", "kick": "3.........2.....", "snare": "....2.......2.1."}
    shout = {"ride": "3...4.2.3...4.2.", "hatp": "....3.......3...", "kick": "4.....2.3.....2.", "snare": "....4..1..1.4..."}
    s.drums(va + 2, 2, {"hatp": "....2.......2..."})
    s.drums(a1, 7, {"hatp": "....3.......3...", "kick": "3.........2.....", "rim": "....2.......2..."})
    s.drums(a1 + 7, 1, {"snare": "..2...3.4.3.3.4.", "kick": "4.......4......."})
    for bar, pat in ((a2, shout), (b1, swing), (a3, shout)):
        s.drums(bar, 7, pat)
        s.hit("crash", bar * 4, 3 if bar != b1 else 2)
    s.drums(a2 + 7, 1, {"kick": "4.......3.......", "snare": "....4...3.4.3...", "tomh": "............3...", "toml": "..............3."})
    s.drums(b1 + 7, 1, {"kick": "4.......4.......", "snare": "4...4...4...4..."})
    s.drums(c1, 7, {"brush": "..1.2.1...1.2.1.", "hatp": "....2.......2...", "ride": "2...2.1.2...2.1."})
    s.roll("snare", (c1 + 7) * 4 + 2, 2, 0.2, 1.0, 6)
    s.drums(a3 + 7, 1, {"kick": "4.....4.........", "snare": "4.....4........."})
    # surf guitar states the theme
    s.guitar(line(a1, A_1) + line(a1 + 4, A_END1), 1.1)
    s.strum(va, 4, "o....... ........", 0.9)
    s.strum(vb, 4, "o....... ........", 0.9)
    s.strum(a2, 8, "..x..... ..x...x.", 0.8, 60)
    s.guitar(line(a2 + 7, "r:2 E4:.5 G4:.5 Bb4:.5~ B4:.5"), 0.9)
    s.strum(b1, 8, "..x...x.", 0.8, 60)
    s.guitar(line(a3, A_1) + line(a3 + 4, A_END2), 0.9)
    s.guitar(line(vb + 3, "r:1 C4:.5 E4:.5 Bb4:.5 A4:.5 F#4:.5 D#4:.5"), 0.9)
    # brass
    s.stabs(va + 3, 1, "....X..X", 0.9)
    s.stabs(a1, 7, "........ .....X.X", 0.75, 70)
    s.block(line(a1 + 7, "r:1.5 D5:.5> E5:.5 r:.5 A5:.5> G5:.5>"), 0.95)
    s.block(line(a2, A_1) + line(a2 + 4, A_END2), 1.0, 0.8)
    s.horns(line(a2, A_CTR, -12), "tbn", 0.8, 2, "lo", -0.3, 0.72)
    s.horns(line(b1, B_CTR), "tbn", 0.62, 3, "lo", -0.2, 0.66)
    s.stabs(b1 + 6, 2, "...X...X X.X.X.X.", 0.9)
    s.stabs(c1 + 3, 1, ".....X.X", 0.7)
    s.horns(line(c1 + 6, "Bb4:2s C5:2s | D#5:2s F#5:2s"), "tpt", 0.9, 2, "hi", 0.3, 0.75)
    s.horns(line(c1 + 6, "E4:2s G4:2s | A4:2s D#4:2s"), "tbn", 0.9, 2, "lo", -0.3, 0.75)
    s.block(line(a3, A_1.replace("E5:1.5>", "E5:1.5>k")) + line(a3 + 4, A_END2.replace("E4:1.5>", "E5:1.5>f")), 1.0, 0.88)
    s.horns(line(a3, A_CTR, -12), "tbn", 0.85, 2, "lo", -0.3, 0.8)
    # muted trumpet talks over the vamps
    s.muted(line(va, "r:4 | r:2.5 E5:.5 G5:.5 E5:.5 | r:.5 Bb4:1> A4:.5 G4:.5 E4:1.5 | r:4"), 1.3)
    s.muted(line(vb, "r:1.5 B4:.5 D5:1.5> B4:.5 | r:1 C#5:1.5> A4:.5 r:1 | r:.5 G5:1> E5:.5 Bb4:.5 G4:1.5 | r:4"), 1.3)
    # vibes: bridge tune and the solo
    s.comp("vib", va, 4, "...x.... ...x..x.", 0.7, 67)
    s.comp("vib", a1, 8, "..x....x ...x....", 0.6, 67)
    s.vibe(line(b1, B_MEL), 1.35, 0.74)
    s.vibe(line(c1, "|".join(C_SOLO.split("|")[:6] + C_SOLO.split("|")[8:10])), 1.05)
    s.comp("vib", vb, 4, "...x.... ...x..x.", 0.7, 67)
    # organ
    s.comp("org", a2, 8, ".x..x...", 0.9, 64)
    s.comp("org", b1, 8, "o.......", 0.9, 62, 3, "838400002")
    s.comp("org", c1, 8, "..x...x.", 0.8, 64)
    s.comp("org", a3, 8, "o.......", 1.0, 64, 4, "888400006")
    return mixdown(s, {"bass": (-19.5, -30, 1), "perc": (-24.5, -14, 1), "kit": (-23, -15, 1), "cym": (-29, -18, 1), "gtr": (-20, -20, 0.6), "gtr2": (-25, -16, 1),
                       "hi": (-20.5, -12, 1), "lo": (-22, -13, 1), "mute": (-22.5, -11, 1), "vib": (-22, -12, 1.1), "org": (-27, -16, 1)}, air=1.5)


# ------------------------------------------------------------ boss: 175 BPM, F minor, 64 bars

BA_CH = "Fm | Fm | Dbm6 | C7b9 | Fm | Abm | Gb7 | C7b9"
BA = ("F4:1> C5:.5 Eb5:1.5> D5:.5 C5:.5 | r:.5 Ab4:.5 B4:.5> Bb4:.5 Ab4:.5 F4:1.5 | Ab4:1> Db5:.5 E5:1.5> Db5:.5 Bb4:.5 | r:.5 G4:.5 Bb4:.5 C5:.5 Db5:.5 E5:1.5> | "
      "F4:1> C5:.5 Eb5:1.5> D5:.5 C5:.5 | r:.5 Ab4:.5 B4:.5 Eb5:.5 B4:.5 Ab5:1.5> | Gb5:.5> E5:.5 Db5:.5 Bb4:.5 Ab4:.5 Bb4:.5 Db5:.5 E5:.5 | G5:1.5> r:.5 E5:.5 C5:.5 Bb4:.5 G4:.5")
BB_CH = "Fm | Gb | Gdim | Gb | Bbm | C7b9 | Dbm | C7b9"
BB = "C5:3> Db5:1 | Db5:2 Bb4:2 | Db5:1.5 E5:.5 G5:2> | Gb5:3 Db5:1 | F5:2> Db5:1 F5:1 | E5:2 G5:2 | Ab5:3> E5:1 | G5:2> E5:2"
BR_CH = "Fm | Fm | Fm | Gb7 C7"
BR = ("F2:.5> F2:.5 C3:.5 Eb3:1> D3:.5 C3:.5 Ab2:.5 | B2:.5> Bb2:.5 Ab2:.5 F2:1> r:.5 E2:.5 E2:.5 | F2:.5> F2:.5 C3:.5 Eb3:1> D3:.5 C3:.5 Ab2:.5 | "
      "Gb2:.5> Gb2:.5 Gb2:.5 r:.5 C3:.5> C3:.5 B2:.5 Bb2:.5")
BH_CH = "Fm | Fm | Dbm6 | Dbm6 | Gb7 | Abm | C7b9 | C7b9"
BH = "F3:2> C4:1 Eb4:1 | Eb4:2 D4:1 C4:1 | r:1 Ab3:1 Db4:1 Bb3:1 | Ab3:1 E3:3> | Gb3:2> Db4:1 E4:1 | Eb4:2> B3:1 Ab3:1 | C4:1 Db4:1 E4:1 G4:1 | Bb4:2> G4:1 E4:1"
BO_CH = "Fm | Fm | Bbm | Fm | Dbm6 | Abm | Gb7 | C7b9"


def toccata(cs: list[Chord], lo: int = 65) -> list[Note]:
    """Organ sixteenths: chord tones tumbling down and climbing back, with leading-note neighbours."""
    out: list[Note] = []
    for i, c in enumerate(cs):
        tones = [m for m in range(lo - 1, lo + 25) if m % 12 in c.pcs]
        if i % 2 == 0:
            top = tones[::-1][:7]
            seq = [top[0], top[0] - 1, top[0], top[1], top[2], top[1] - 1, top[1], top[2], top[3], top[2] - 1, top[2], top[3], top[4], top[3], top[4], top[5]]
        else:
            seq = [tones[(j // 4) + (j % 4 if j % 4 < 3 else 1)] for j in range(16)]
        out += [Note(c.beat + j / 4, 0.25, m, ">" if j % 4 == 0 else "") for j, m in enumerate(seq)]
    return out


def boss() -> F:
    s = Song("boss", 15120, 64)
    r1, a1, a2, b1, r2, h1, o1, a3, b2 = 0, 4, 12, 20, 28, 32, 40, 48, 56
    for bar, text in ((r1, BR_CH), (a1, BA_CH), (a2, BA_CH), (b1, BB_CH), (r2, BR_CH), (h1, BH_CH), (o1, BO_CH), (a3, BA_CH), (b2, BB_CH)):
        s.ch += chords(bar, text)
    s.dyn = [(0, 0), (4, -0.8), (11.9, -0.5), (12, 0.3), (19.9, 0.3), (20, -0.5), (27.9, 0.8), (28, 0), (31.9, 0.3), (32, -2), (36, -1.5), (39.8, 0.8), (40, -0.8), (47.9, 0), (48, 1), (63.9, 1)]
    # bass
    for bar in (r1, r2):
        s.bass(line(bar, BR, 0), pick=0.9, base=0.88)
        s.horns(line(bar, BR), "btb", 1.0, 2, "lo", -0.15, 0.92)
        s.horns(line(bar, BR, 12), "tbn", 0.8, 2, "lo", 0.15, 0.9)
        s.guitar(line(bar, BR, 12), 1.0)
        s.org_line(line(bar, BR, 12), 0.9, "888800000", 0.2)
    pedal = [Note(b * 4 + j / 2, 0.5, 29 + (12 if j in (3, 6) else 0), ">" if j in (0, 3, 6) else "") for bar in (b1, b2) for b in range(bar, bar + 8) for j in range(8)]
    s.bass(pedal, pick=0.85, base=0.84, legato=0.85)
    for bar in (a1, a2, o1, a3):
        s.bass(eighths(span(s, bar, 8), 29), pick=0.85, base=0.86, legato=0.85)
    s.bass([Note(c.beat + b, d, 29 + (c.root - 29) % 12, ">") for c in span(s, h1, 8) for b, d in ((0, 2.4), (2.5, 0.5), (3, 1))], pick=0.8, base=0.9)
    # drums
    heavy = {"kick": "4.4...4.4.4...4.", "snare": "....4..1....4.12", "ride": "4.2.4.2.4.2.4.2.", "hatp": "....3.......3..."}
    tribal = {"kick": "4...4...4...4...", "toml": "4.3.3.4.3.3.4.3.", "tomm": "......3.......33", "snare": "....3.......3..."}
    for bar in (r1, r2):
        s.drums(bar, 3, tribal)
        s.drums(bar + 3, 1, {"kick": "4.4.4...4.4.4.4.", "snare": "4.4.4...33334444"})
        s.hit("crash", bar * 4, 4)
        s.hit("timp41", bar * 4, 4)
        s.roll("timp41", (bar + 3) * 4 + 2, 2, 0.4, 1.0, 6)
    groove(s, a1, 8, heavy, 1)
    groove(s, a2, 8, heavy, 2)
    groove(s, a3, 8, heavy, 1)
    groove(s, o1, 8, heavy | {"ride": "4...4...4...4...", "hat": "3.3.3.3.3.3.3.3."}, 0)
    for bar in (b1, b2):
        groove(s, bar, 8, tribal | {"ridebell": "4...4...4...4..."}, 2)
        for b in range(8):
            s.hit(f"timp{(41, 42, 43, 42, 46, 36, 37, 36)[b]}", (bar + b) * 4, 4)
    s.drums(h1, 7, {"kick": "4.........4.....", "snare": "........4.......", "ridebell": "3...3...3...3...", "toml": "............2.33"})
    s.roll("snare", (h1 + 6) * 4, 8, 0.15, 1.0, 4)
    s.hit("crash", h1 * 4, 4)
    s.hit("crash", (h1 + 4) * 4, 4)
    for b, m in enumerate((41, 41, 37, 37, 42, 44, 36, 36)):
        s.hit(f"timp{m}", (h1 + b) * 4, 4)
        s.hit(f"timp{m}", (h1 + b) * 4 + 2.5, 3)
    for b, m in ((0, "F4"), (2, "E4"), (4, "Gb4"), (6, "G4")):
        s.put("bell", s.t((h1 + b) * 4), bell(midi(m), 3.6, 0.9), 1.0, 0.35)
    # tune
    s.horns(line(a1, BA, -12), "tbn", 1.0, 3, "lo", -0.1, 0.88)
    s.horns(line(a1, BA, -24), "btb", 0.7, 1, "lo", -0.3, 0.88)
    s.stabs(a1, 8, "......X. ..X...X.", 0.8, 74, low=False, base=0.86)
    s.block(line(a2, BA), 1.0, 0.9)
    s.horns(line(a2, BA, -12), "tbn", 0.8, 2, "lo", -0.2, 0.88)
    s.guitar(line(a2, BA), 0.9, "trem")
    chug = [Note(c.beat + j / 2, 0.5, 41 + (c.root - 41) % 12, ">" if j % 3 == 0 else "") for c in span(s, a1, 8) + span(s, o1, 8) for j in range(int(c.dur * 2))]
    s.guitar(chug, 0.8, "chug")
    for bar, k in ((b1, 0), (b2, 1)):
        notes = line(bar, BB)
        t0, x = theremin([(s.t(x.beat), s.t(x.beat + x.dur) - s.t(x.beat), x.m + 12.0) for x in notes])
        s.put("ther", t0, x, 1.0, 0.1)
        s.horns(notes, "tpt", 0.8, 2, "hi", 0.3, 0.8 + 0.08 * k)
        s.stabs(bar, 8, "...X..X.", 0.85, 68, base=0.88)
        s.comp("org", bar, 8, "o.......", 1.0, 64, 4, "888800008")
        s.guitar([Note(c.beat + j / 2, 0.5, 65 + (0, 1, 0, -1, 0, 1, 3, 1)[j], "") for c in span(s, bar, 8) for j in range(8)] if k else [], 0.6, "chug")
    s.horns(line(h1, BH), "tbn", 1.0, 3, "lo", 0.0, 0.92)
    s.horns(line(h1, BH, -12), "btb", 0.9, 2, "lo", -0.2, 0.92)
    s.comp("org", h1, 8, "o.......", 1.3, 65, 4, "888888888")
    s.horns(line(h1 + 6, "Db5:2s E5:2s | G5:2s Bb5:2s"), "tpt", 0.8, 2, "hi", 0.3, 0.85)
    s.guitar([Note(c.beat, 4, 41 + (c.root - 41) % 12, ">") for c in span(s, h1, 8)], 0.9)
    s.comp("org", a1, 8, "x..x..x.", 0.9, 62, 4, "888600000")
    s.comp("org", a2, 8, "o...o...", 0.9, 64, 4, "888800006")
    s.org_line(toccata(span(s, o1, 8)), 1.0, "888806008", 0.6)
    s.stabs(o1, 8, "X......X ...X....", 0.85, 68, base=0.88)
    s.block(line(a3, BA), 1.0, 0.95)
    s.horns(line(a3, BA, -12), "tbn", 0.8, 2, "lo", -0.2, 0.92)
    s.org_line(line(a3, BA, 12), 0.9, "888800008", 0.3)
    s.guitar(line(a3, BA), 0.9, "trem")
    return mixdown(s, {"bass": (-20, -30, 1), "kit": (-19, -15, 1), "cym": (-28, -20, 1), "timp": (-26, -12, 1), "gtr": (-23, -20, 0.6), "hi": (-21, -13, 1), "lo": (-19.5, -14, 1),
                       "org": (-22.5, -14, 1), "ther": (-26.5, -10, 1), "bell": (-27, -9, 1)}, air=1.5)


# ------------------------------------------------------------ stings

def victory() -> F:
    s = Song("victory", 17640, 5, 0.5, 1.4)
    s.ch = chords(0, "E9 | A7 B7 | C9 D9 | E69 | E69")
    mel = line(0, "E4:1> B4:.5 D5:1.5> C#5:.5 B4:.5 | r:.5 C#5:.5 E5:.5 C#5:.5 D#5:.5 F#5:.5 A5:1> | G5:1.5> E5:.5 A5:1.5> F#5:.5 | B5:3.5k r:.5 | E5:.5> r:3.5")
    s.block(mel, 1.0, 0.92)
    s.horns(line(0, "r:2 G#3:1 A3:1 | C#4:2 B3:1 D#4:1 | E3:2 F#3:2 | G#3:1 B3:1 C#4:1.5 r:.5 | E3:.5> r:3.5"), "tbn", 0.9, 2, "lo", -0.3, 0.88)
    s.guitar(line(0, "E4:1> B4:.5 D5:1.5> C#5:.5 B4:.5 | r:.5 C#5:.5 E5:.5 C#5:.5 D#5:.5 F#5:.5 A5:1> | G5:1.5 E5:.5 A5:1.5 F#5:.5 | E5:1 B4:.5 G#4:.5 E4:1.5 r:.5 | E3:4>"), 0.9)
    s.bass(eighths(span(s, 0, 3)) + line(3, "E1:3.5> r:.5 | E1:1> r:3"), pick=0.6, base=0.86)
    s.drums(0, 1, SURF)
    s.drums(1, 1, SURF)
    s.drums(2, 1, {"snare": "4.....4.3.3.4.44", "kick": "4.....4.4.....4.", "hat": "3.2.3.2.3.2.3.2."})
    s.drums(3, 1, {"kick": "4...............", "crash": "4..............."})
    s.roll("timp40", 12, 3.4, 0.35, 0.8, 6, 0.6)
    s.roll("snare", 14, 1.9, 0.15, 0.9, 6, 0.7)
    s.drums(4, 1, {"kick": "4...............", "crash": "4...............", "snare": "4..............."})
    s.hit("timp40", 16, 4)
    s.comp("org", 0, 3, "x..x..x.", 0.9, 64, 4, "888400006")
    s.comp("org", 3, 1, "o......x", 1.0, 64, 4, "888600008")
    s.vibe([Note(12 + i * 0.25, 0.4, m, "") for i, m in enumerate((64, 68, 71, 73, 76, 80, 83, 85, 88, 92))], 1.0, 0.8)
    s.vibe(line(4, "E6:4"), 1.0, 0.9)
    return mixdown(s, {"bass": (-20.5, -30, 1), "kit": (-19.5, -15, 1), "cym": (-26, -16, 1), "timp": (-25, -12, 1), "gtr": (-23, -18, 0.6), "hi": (-19.5, -11, 1), "lo": (-21, -12, 1),
                       "org": (-27, -15, 1), "vib": (-25, -10, 1.1)}, loop=False)


def defeat() -> F:
    s = Song("defeat", 26460, 3, 0.62, 1.4)
    s.ch = chords(0, "Em7 | C9 B7b9 | Em69")
    s.muted(line(0, "E5:1> B4:.5 Bb4:1.5> A4:.5 G4:.5 | E4:.5 G4:.5 Bb4:1> A4:.5 F#4:.5 D#4:1 | E4:3.5 r:.5"), 1.0)
    s.horns(line(0, "r:4 | r:4 | r:1 Bb3:.45> A3:.45> G#3:.5> G3:1.6>f"), "tbn", 0.6, 1, "lo", -0.25, 0.6)
    s.bass(line(0, "E2:1> D2:1 C#2:1 B1:1 | C2:1> G1:1 B1:1> F#1:1 | E1:4>"), base=0.72)
    s.drums(0, 2, {"brush": "2...2.1.2...2.1.", "ride": "2...1.1.2...1.1."})
    s.drums(2, 1, {"kick": "2...............", "crash": "1...............", "bongol": "....2.2.2......."})
    s.comp("vib", 0, 2, "o...o...", 0.8, 64, 4)
    s.vibe([Note(8 + i * 0.12, 3.4, m, "") for i, m in enumerate((52, 59, 66, 67, 73))], 0.9, 0.6, 0.2)
    s.comp("org", 0, 3, "o.......", 0.8, 60, 3, "806000000")
    return mixdown(s, {"bass": (-20, -26, 1), "kit": (-28, -14, 1), "cym": (-32, -14, 1), "perc": (-29, -12, 1), "mute": (-18.5, -9, 1), "lo": (-24, -10, 1), "vib": (-22.5, -10, 1.1), "org": (-28, -14, 1)},
                   -17, loop=False)


GRID = {"menu": (23520, 48), "run_splash": (17640, 64), "run_tight": (17640, 64), "boss": (15120, 64), "victory": (17640, 5), "defeat": (26460, 3)}  # samples per beat, bars
MENU_FORM = (VAMP, A_CH, A_CH, B_CH, VAMP, MC_CH, A_CH)
RUN_FORM = (A_CH, A_CH, B_CH, A_CH, C_CH, D_CH, E_CH, A_CH)
BOSS_FORM = (BR_CH, BA_CH, BA_CH, BB_CH, BR_CH, BH_CH, BO_CH, BA_CH, BB_CH)
HARMONY = {"menu": chords(0, "|".join(MENU_FORM)), "run_splash": chords(0, "|".join(RUN_FORM)), "run_tight": chords(0, "|".join(RUN_FORM)), "boss": chords(0, "|".join(BOSS_FORM))}
SONGS: dict[str, Callable[[], F]] = {"menu": menu, "run_splash": run_splash, "run_tight": run_tight, "boss": boss, "victory": victory, "defeat": defeat}

if __name__ == "__main__":
    for nm in sys.argv[1:] or list(SONGS):
        x = SONGS[nm]()
        write_ogg(OUT / "music" / f"{nm}.ogg", x)
        print(f"{nm}: {x.shape[1]} samples, {x.shape[1] / SR:.2f} s, {lufs(x):.1f} LUFS")
