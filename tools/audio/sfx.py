"""Splash Page sound effects, mono, peak -3 dBFS. Usage: python3 sfx.py [names]"""
from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path

import numpy as np

from synth import OUT, SR, Band, F, band, bell, brass, db, drum, eq, eqp, metal, midi, organ, pluck, read_audio, rng, room_ir, sfft, tt, vibes, write_wav

FX: dict[str, Callable[[], F]] = {}


def fx(f: Callable[[], F]) -> Callable[[], F]:
    FX[f.__name__] = f
    return f


# ------------------------------------------------------------ building blocks

def mix(*parts: tuple[float, float, F]) -> F:
    """(start seconds, gain, signal)"""
    n = max(int(t * SR) + len(x) for t, _, x in parts)
    out = np.zeros(n)
    for t, g, x in parts:
        i = int(t * SR)
        out[i : i + len(x)] += g * x
    return out


def noise(key: str, dur: float, *b: Band) -> F:
    x = eqp(rng("sfx", key).standard_normal(int(dur * SR)), *b)
    return np.asarray(x / (np.sqrt((x**2).mean()) * 3 + 1e-9))


def ad(dur: float, att: float, dec: float) -> F:
    t = tt(dur)
    return np.asarray(np.clip(t / att, 0, 1) ** 0.7 * np.exp(-np.maximum(t - att, 0) / dec) * np.clip((dur - t) / (0.3 * dur), 0, 1))


def hump(dur: float, peak: float, sharp: float = 1.5) -> F:
    """Swell to `peak` (0..1 of dur) and away, zero at both ends."""
    u = np.linspace(0, 1, int(dur * SR))
    return np.asarray((np.where(u < peak, u / peak, (1 - u) / (1 - peak))) ** sharp)


def glide(dur: float, f0: float, f1: float, tau: float, shape: tuple[float, ...] = (1.0,)) -> F:
    """Tone falling or rising from f0 towards f1 with time constant tau. shape = harmonic levels."""
    t = tt(dur)
    ph = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / tau)) / SR
    return np.asarray(sum(a * np.sin((i + 1) * ph) for i, a in enumerate(shape)))


def sweep(key: str, dur: float, pts: list[tuple[float, float]], q: float = 1.2) -> F:
    """Noise through a moving band-pass, made by crossfading overlapping filtered windows."""
    n = int(dur * SR)
    raw = rng("sfx", key).standard_normal(n + 2048)
    out = np.zeros(n + 2048)
    w = np.hanning(1025)[:1024]
    for i in range(0, n + 1024, 512):
        f = float(np.exp(np.interp(i / n, [p for p, _ in pts], np.log([v for _, v in pts]))))
        seg = eqp(raw[i : i + 1024] if i + 1024 <= len(raw) else np.zeros(1024), band("bp", f, q), band("lp", f * 3))
        out[i : i + 1024] += seg * w
    out = out[512 : n + 512]
    return np.asarray(out / (np.abs(out).max() + 1e-9))


def crackle(key: str, dur: float, rate: float, lo: float, hi: float, env: F | None = None) -> F:
    """Paper, rubble and sparks: random tiny resonant grains."""
    r = rng("crackle", key)
    n = int(dur * SR)
    out = np.zeros(n + 2000)
    for _ in range(int(rate * dur)):
        p = int(r.integers(0, n))
        f = np.exp(r.uniform(np.log(lo), np.log(hi)))
        t = np.arange(int(r.uniform(0.002, 0.012) * SR)) / SR
        g = r.exponential(0.35) * np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * np.exp(-t / r.uniform(0.0006, 0.003)) * np.clip(t / 0.0003, 0, 1)
        out[p : p + len(t)] += g
    out = out[:n]
    if env is not None:
        out = out * env
    return np.asarray(out / (np.abs(out).max() + 1e-9))


def verb(x: F, wet: float, t60: float = 0.7, tail: float = 0.4) -> F:
    ir = room_ir(t60, 0.006, 0.5)[0]
    m = sfft.next_fast_len(len(x) + len(ir))
    w = sfft.irfft(sfft.rfft(x, m) * sfft.rfft(ir, m), m)[: len(x) + int(tail * SR)]
    w *= np.concatenate([np.ones(len(x)), np.linspace(1, 0, int(tail * SR)) ** 1.5])
    dry = np.pad(x, (0, len(w) - len(x)))
    return np.asarray(dry + w * wet * np.sqrt((x**2).sum() / ((w**2).sum() + 1e-12)))


VOWEL = {"ah": (780, 1200, 2600), "eh": (600, 1850, 2600), "ay": (420, 2150, 2800), "oo": (330, 850, 2300), "mm": (260, 1000, 2100)}


def voice(dur: float, pitch: list[tuple[float, float]], vowels: list[tuple[float, str]], key: str, size: float = 1.0, breath: float = 0.05) -> F:
    """Formant singer: harmonics weighted by gliding vowel formants. Times are 0..1 of dur."""
    r = rng("voice", key)
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    t = u * dur
    f0 = np.exp(np.interp(u, [p for p, _ in pitch], np.log([v for _, v in pitch])))
    f0 = f0 * (1 + 0.012 * np.sin(2 * np.pi * r.uniform(5, 6.5) * t + r.uniform(0, 6))) * (1 + np.interp(u, np.linspace(0, 1, 12), r.normal(0, 0.006, 12)))
    ph = 2 * np.pi * np.cumsum(f0) / SR
    fm = [np.interp(u, [p for p, _ in vowels], [VOWEL[v][i] * size for _, v in vowels]) for i in range(3)]
    nz = r.standard_normal(n)
    out = np.zeros(n)
    for k in range(1, int(4800 / f0.min()) + 1):
        f = k * f0
        a = sum(g * np.exp(-0.5 * ((f - c) / w) ** 2) for c, w, g in zip(fm, (95, 130, 190), (1.0, 0.55, 0.25)))
        out += (a + 0.03) * k**-0.55 * np.sin(k * ph + 0.3 * k) * (f < 4800)
    out += breath * eqp(nz, band("bp", float(fm[1].mean()), 1.0))
    return np.asarray(out / (np.abs(out).max() + 1e-9))


def chord(names: str, dur: float, vel: float, kind: str, style: str = "sus", key: str = "", spread: float = 0.006) -> F:
    parts = []
    for i, nm in enumerate(names.split()):
        for p in range(2):
            r = rng("chord", key, nm, i, p)
            parts.append((abs(r.normal(0, spread)), 0.7, brass(midi(nm) + r.normal(0, 0.05), dur, vel, r, kind, style)))
    return mix(*parts)


def run(names: str, step: float, dur: float, vel: float, hard: float = 0.3) -> F:
    return mix(*[(i * step, 1.0, vibes(midi(nm), dur, vel, rng("run", i), hard)) for i, nm in enumerate(names.split())])


def soft(x: F, top: float = 2600) -> F:
    """For sounds that fire many times a second: roll off the tiring band."""
    return eqp(x, band("lp", top), band("pk", 3200, 0.8, -4))


def boom(dur: float, f0: float, f1: float, dec: float, drive: float = 1.6) -> F:
    """Thud with an asymmetric drive and a midrange knock, so it still speaks on laptop speakers."""
    low = np.tanh(drive * (glide(dur, f0, f1, 0.045) * ad(dur, 0.003, dec) + 0.18)) - np.tanh(drive * 0.18)
    knock = glide(dur, f0 * 3.4, f0 * 1.9, 0.020, (1, 0.4)) * ad(dur, 0.002, min(0.035, dec / 2))
    return np.asarray((0.85 * low / np.tanh(drive) + 0.55 * knock) * np.clip((dur - tt(dur)) / 0.02, 0, 1))


def loud(x: F, drive: float) -> F:
    """Round the peaks off, for the moments that must feel big at the same peak level."""
    return np.asarray(np.tanh(drive * x / np.abs(x).max()))


# ------------------------------------------------------------ weapons (soft, short)

@fx
def punch() -> F:
    return soft(mix((0.0, 0.25, sweep("punch", 0.05, [(0, 500), (1, 1100)]) * hump(0.05, 0.8)), (0.022, 0.8, glide(0.11, 260, 92, 0.022, (1, 0.45, 0.2)) * ad(0.11, 0.003, 0.034)),
                    (0.022, 0.85, noise("punch", 0.06, band("bp", 850, 0.5)) * ad(0.06, 0.002, 0.014))), 2500)


@fx
def laser() -> F:
    a = glide(0.15, 1250, 330, 0.050, (1, 0.22, 0.10)) + 0.6 * glide(0.15, 1262, 334, 0.050)
    return soft(verb(a * ad(0.15, 0.005, 0.040), 0.22, 0.25, 0.06), 2100)


@fx
def zap() -> F:
    r = rng("zap")
    n = int(0.17 * SR)
    gate = np.repeat(r.uniform(0.15, 1, 48), n // 48 + 1)[:n]
    gate = eqp(gate, band("lp", 700))
    buzz = np.tanh(3 * glide(0.17, 150, 118, 0.08)) * 0.5 + noise("zap", 0.17, band("bp", 1150, 0.9))
    return soft(buzz * gate * ad(0.17, 0.004, 0.050) + 0.35 * glide(0.17, 900, 300, 0.03) * ad(0.17, 0.003, 0.02), 1900)


@fx
def disc() -> F:
    t = tt(0.21)
    spin = 0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(np.interp(t, [0, 0.21], [38, 24])) / SR)
    air = sweep("disc", 0.21, [(0, 700), (0.35, 1300), (1, 600)], 1.6)
    tone = glide(0.21, 540, 430, 0.10, (1, 0.12))
    return soft((air * 0.8 + tone * 0.35) * (0.3 + 0.7 * spin) * hump(0.21, 0.28, 1.2), 2300)


@fx
def shield() -> F:
    t = tt(0.42)
    x = sum(a * np.sin(2 * np.pi * f * t + 1.2 * np.sin(2 * np.pi * 6 * t) * 0.1 + i) for i, (f, a) in enumerate(((247, 0.8), (370, 0.7), (494, 0.45), (740, 0.2), (1111, 0.08))))
    return soft(verb(x * ad(0.42, 0.020, 0.10) + 0.7 * noise("shield", 0.42, band("bp", 700, 0.8)) * ad(0.42, 0.012, 0.03), 0.3, 0.5, 0.12), 2600)


@fx
def stomp() -> F:
    d = 0.5
    return eqp(mix((0, 1.0, boom(d, 130, 44, 0.12, 1.9)), (0, 0.95, noise("stomp", 0.2, band("lp", 1100), band("hp", 120)) * ad(0.2, 0.002, 0.045)),
                   (0.03, 0.40, crackle("stomp", 0.38, 150, 300, 1800, ad(0.38, 0.01, 0.10)))), band("lp", 3200), band("hp", 32))


@fx
def inkbomb_throw() -> F:
    return soft(mix((0, 0.55, glide(0.10, 230, 560, 0.05, (1, 0.15)) * ad(0.10, 0.006, 0.028)), (0.03, 0.7, sweep("ibt", 0.24, [(0, 450), (0.4, 1000), (1, 420)], 1.3) * hump(0.24, 0.35))), 2300)


def drops(key: str, count: int, dur: float, lo: float, hi: float) -> F:
    r = rng("drops", key)
    parts = [(0.0, 0.0, np.zeros(int(dur * SR)))]
    for _ in range(count):
        at = float(dur * 0.8 * r.beta(1.1, 2.6))
        f = float(r.uniform(lo, hi))
        parts.append((at, float(r.uniform(0.2, 0.8) * (1 - at / dur)), glide(0.06, f, f * r.uniform(1.6, 2.4), 0.03) * ad(0.06, 0.003, 0.012)))
    return mix(*parts)


@fx
def inkbomb_splat() -> F:
    return eqp(mix((0, 1.0, noise("splat", 0.16, band("lp", 1300), band("hp", 120)) * ad(0.16, 0.002, 0.030)), (0, 0.8, glide(0.18, 170, 70, 0.03) * ad(0.18, 0.002, 0.05)),
                   (0.015, 0.7, drops("splat", 16, 0.42, 260, 900)), (0.02, 0.35, sweep("splat2", 0.3, [(0, 1500), (1, 500)], 0.9) * ad(0.3, 0.02, 0.07))), band("lp", 3600))


@fx
def star() -> F:
    r = rng("star")
    return soft(mix((0, 0.8, pluck(64, 0.05, 0.8, r, bright=0.35, t60=0.25, damp=0.3, tail=0.05, slide=5, slide_t=0.03)),
                    (0.004, 0.30, sweep("star", 0.09, [(0, 1500), (1, 800)], 1.3) * hump(0.09, 0.25))), 2400)


@fx
def hit() -> F:
    return soft(mix((0, 0.7, glide(0.060, 420, 190, 0.012, (1, 0.35, 0.12)) * ad(0.060, 0.002, 0.014)), (0, 0.8, noise("hit", 0.035, band("bp", 1050, 0.7)) * ad(0.035, 0.0015, 0.008))), 2300)


@fx
def kill() -> F:
    return soft(mix((0, 0.9, glide(0.09, 240, 620, 0.030, (1, 0.10)) * ad(0.09, 0.004, 0.022)), (0.010, 0.65, noise("kill", 0.11, band("bp", 900, 0.6)) * ad(0.11, 0.008, 0.030))), 2300)


@fx
def hurt() -> F:
    r = rng("hurt")
    return eqp(mix((0, 1.3, boom(0.22, 180, 80, 0.05)), (0, 1.0, noise("hurt", 0.09, band("lp", 1900)) * ad(0.09, 0.002, 0.018)),
                   (0.015, 0.7, brass(51, 0.11, 0.8, r, "tbn", "fall", scoop=0)), (0.015, 0.6, brass(57, 0.11, 0.8, r, "tbn", "fall", scoop=0))), band("lp", 3800))


@fx
def leap() -> F:
    t = tt(0.40)
    flap = 1 - 0.55 * np.clip(np.sin(2 * np.pi * (13 * t + 14 * t**2)), 0, 1) * np.clip((t - 0.10) / 0.05, 0, 1)
    return eqp(sweep("leap", 0.40, [(0, 260), (0.3, 1150), (1, 380)], 0.9) * hump(0.40, 0.27, 1.4) * flap + 0.35 * noise("leapb", 0.40, band("lp", 320)) * hump(0.40, 0.3), band("lp", 4200))


# ------------------------------------------------------------ pickups and rewards

@fx
def ink() -> F:
    return soft(mix((0, 0.9, glide(0.075, 480, 860, 0.022, (1, 0.08)) * ad(0.075, 0.003, 0.017)), (0.018, 0.25, glide(0.05, 900, 1300, 0.02) * ad(0.05, 0.003, 0.010))), 2600)


@fx
def coin() -> F:
    return soft(mix((0, 0.6, vibes(83, 0.05, 0.7, rng("c1"), 0.25)), (0.065, 0.8, vibes(88, 0.12, 0.8, rng("c2"), 0.25)))[: int(0.36 * SR)] * np.exp(-tt(0.36) / 0.10) * np.linspace(1, 0, int(0.36 * SR)), 3200)


@fx
def heal() -> F:
    pad = mix(*[(0.04 * i, 0.5, voice(0.75, [(0, f), (1, f)], [(0, "oo"), (1, "ah")], f"heal{i}", breath=0.1) * hump(0.75, 0.4)) for i, f in enumerate((330, 415, 494))])
    return eqp(verb(mix((0, 1.0, run("E4 G#4 B4 E5 G#5", 0.075, 0.35, 0.7, 0.15)), (0, 0.22, pad)), 0.45, 0.9, 0.35), band("lp", 4200))


@fx
def levelup() -> F:
    b = mix((0, 1, chord("E4 G#4 B4", 0.09, 0.85, "tpt", "stab", "l1")), (0.13, 1, chord("E4 G#4 B4", 0.09, 0.85, "tpt", "stab", "l2")), (0.26, 1.15, chord("E4 B4 D5 G#5", 0.55, 0.95, "tpt", "sus", "l3")),
            (0.26, 1.0, chord("E3 B3", 0.55, 0.9, "tbn", "sus", "l4")))
    return eqp(verb(mix((0, 1, b), (0.26, 0.7, run("E5 G#5 B5 D6 E6 G#6", 0.045, 0.3, 0.7)), (0.26, 0.22, drum("crash", 2, 0)[: int(0.9 * SR)] * np.linspace(1, 0, int(0.9 * SR))), (0.26, 0.5, drum("timp40", 3)[:SR])),
                    0.35, 0.9, 0.4), band("pk", 3000, 0.7, -3))


@fx
def longbox_open() -> F:
    creak = noise("creak", 0.34, band("bp", 420, 3.5)) * (0.4 + 0.6 * (np.sin(2 * np.pi * np.cumsum(np.linspace(20, 46, int(0.34 * SR))) / SR) > 0.1)) * hump(0.34, 0.7)
    creak = eqp(creak, band("lp", 2200))
    lid = mix((0, 1, boom(0.16, 170, 95, 0.035)), (0, 0.8, noise("lid", 0.09, band("bp", 520, 0.7)) * ad(0.09, 0.002, 0.018)))
    flutter = crackle("lbx", 0.5, 260, 900, 4200, hump(0.5, 0.2))
    return verb(mix((0, 0.8, creak), (0.30, 0.9, lid), (0.36, 0.14, flutter), (0.38, 0.9, run("B4 E5 F#5 B5 C#6 E6", 0.055, 0.45, 0.65)), (0.36, 0.35, chord("E4 B4 F#5", 0.5, 0.45, "horn", "swell", "lb"))), 0.35, 0.9, 0.4)


@fx
def evolve() -> F:
    c = [("C4 G4 C5 E5", "C3 G3", 0.0, 0.30), ("D4 A4 D5 F#5", "D3 A3", 0.36, 0.30), ("E4 B4 E5 G#5 B5", "E2 B2 E3 G#3", 0.72, 1.35)]
    parts: list[tuple[float, float, F]] = []
    for i, (hi, lo, at, d) in enumerate(c):
        st = "swell" if i == 2 else "sus"
        parts += [(at, 0.9, chord(hi, d, 0.95, "tpt", st, f"ev{i}")), (at, 1.0, chord(lo, d, 0.95, "tbn", st, f"evl{i}")), (at, 0.8, drum(("timp36", "timp38", "timp40")[i], 3))]
    parts += [(0.0, 0.35, sweep("evr", 0.74, [(0, 300), (1, 3200)], 0.8) * np.linspace(0, 1, int(0.74 * SR)) ** 2), (0.72, 0.5, drum("crash", 3, 1)), (0.72, 0.9, boom(0.9, 120, 41, 0.25)),
              (0.74, 0.6, run("E5 G#5 B5 E6 G#6 B6 E7", 0.06, 0.7, 0.7)), (0.72, 0.55, bell(midi("E5"), 2.0, 0.8))]
    return eqp(verb(np.tanh(0.7 * mix(*parts)), 0.35, 1.3, 0.6), band("pk", 3000, 0.7, -3))


@fx
def plate() -> F:
    clank = metal(501, 0.6, 380, 5200, 26, 0.45, -0.35) * ad(0.6, 0.001, 0.12)
    rollers = noise("roll", 0.36, band("bp", 260, 1.0)) * (0.5 + 0.5 * np.sin(2 * np.pi * 19 * tt(0.36))) * hump(0.36, 0.6)
    thunk = mix((0, 1.1, boom(0.4, 150, 52, 0.09, 2.2)), (0, 1.0, noise("pl", 0.08, band("lp", 2200), band("hp", 200)) * ad(0.08, 0.001, 0.016)), (0, 0.55, clank))
    shimmer = mix((0, 0.6, run("E5 B5 D6 F#6 B6 E7", 0.05, 0.8, 0.55, 0.2)), (0, 0.10, metal(502, 1.1, 4200, 9500, 40, 0.8, -0.2) * hump(1.1, 0.25)))
    return verb(mix((0, 0.6, rollers), (0.30, 1.0, thunk), (0.44, 0.35, mix((0, 1, boom(0.16, 200, 90, 0.03)), (0, 0.2, clank))), (0.46, 0.8, shimmer)), 0.32, 1.0, 0.45)


@fx
def rescue() -> F:
    r = rng("rescue")
    parts: list[tuple[float, float, F]] = []
    for i in range(22):
        f = float(r.choice([165, 196, 247, 294, 330, 392]) * r.uniform(0.94, 1.06))
        d = float(r.uniform(0.7, 1.15))
        x = voice(d, [(0, f * 0.85), (0.18, f * 1.35), (0.6, f * 1.22), (1, f * 0.8)], [(0, "ah"), (0.35, "eh"), (1, "ay")], f"r{i}", float(r.uniform(0.92, 1.2)), 0.25)
        parts.append((float(r.beta(1.3, 3) * 0.35), float(r.uniform(0.3, 0.8)), x * hump(d, 0.22, 0.9)))
    for i in range(46):  # applause
        parts.append((float(0.12 + 1.05 * r.beta(1.4, 1.8)), float(r.uniform(0.15, 0.55)), noise(f"clap{i}", 0.035, band("bp", float(r.uniform(850, 1700)), 1.4)) * ad(0.035, 0.001, 0.007)))
    whistle = glide(0.34, 1150, 1720, 0.07) * hump(0.34, 0.5) * (1 + 0.1 * np.sin(2 * np.pi * 28 * tt(0.34)))
    return eqp(verb(mix(*parts, (0.32, 0.10, whistle), (0.05, 0.45, chord("E4 G#4 B4", 0.35, 0.6, "tpt", "sus", "rs"))), 0.35, 0.8, 0.35), band("pk", 2900, 0.7, -5), band("lp", 7000))


def shout(file: str, cuts: list[tuple[float, float, float]], semis: float) -> F:
    """Recorded voice from sources/, pitch-shifted. cuts = (start in the recording, end, start in the result), seconds."""
    raw = read_audio(Path(__file__).parent / "sources" / file, 1, f"rubberband=pitch={2 ** (semis / 12):.5f}:formant=shifted")[0]
    parts = []
    for a, b, at in cuts:
        x = raw[int(a * SR) : int(b * SR)].copy()
        i, o = int(0.008 * SR), int(0.06 * SR)
        x[:i] *= np.linspace(0, 1, i)
        x[-o:] *= np.linspace(1, 0, o) ** 1.5
        parts.append((at, 1.0, x / np.abs(x).max()))
    return mix(*parts)


@fx
def help() -> F:  # noqa: A001 - contract name
    x = shout("help_freesound_539276.mp3", [(0.02, 0.52, 0.0), (0.78, 1.70, 0.50)], -1)
    return verb(eqp(x, band("hp", 250), band("pk", 2600, 0.7, 4), band("lp", 8000)), 0.15, 0.4, 0.15)


# ------------------------------------------------------------ the panel

@fx
def panel_warn() -> F:
    parts: list[tuple[float, float, F]] = []
    for i, (at, hi, lo, d) in enumerate(((0.0, "Bb4 E5", "E2 Bb3", 0.11), (0.36, "B4 F5", "F2 B3", 0.11), (0.72, "C5 F#5", "F#2 C4", 0.48))):
        st = "stab" if i < 2 else "shake"
        parts += [(at, 0.8, chord(hi, d, 0.92, "tpt", st, f"pw{i}")), (at, 1.0, chord(lo, d, 0.95, "btb", "stab" if i < 2 else "sus", f"pwl{i}")), (at, 0.8, drum(f"timp{40 + i}", 3)[: int(0.7 * SR)]),
                  (at, 0.35, drum("snare", 3, i))]
    x = verb(mix(*parts), 0.3, 0.7, 0.3)
    n = int(1.5 * SR)
    x = np.pad(x, (0, max(0, n - len(x))))[:n]
    return eqp(x * np.clip(np.linspace(n / (0.35 * SR), 0, n), 0, 1), band("pk", 3000, 0.7, -3))


@fx
def panel_close() -> F:
    whoosh = sweep("pcw", 0.13, [(0, 250), (1, 1400)], 0.8) * np.linspace(0, 1, int(0.13 * SR)) ** 2
    slam = mix((0, 0.95, boom(0.5, 140, 44, 0.09, 2.4)), (0, 1.7, noise("pc", 0.14, band("lp", 2600), band("hp", 260)) * ad(0.14, 0.001, 0.024)), (0.013, 1.1, noise("pc2", 0.12, band("bp", 1000, 0.7)) * ad(0.12, 0.001, 0.022)),
               (0.02, 0.42, crackle("pc", 0.42, 420, 800, 4200, ad(0.42, 0.004, 0.09))))
    return loud(verb(mix((0, 0.5, whoosh), (0.125, 1.0, np.tanh(1.2 * slam))), 0.25, 0.6, 0.2), 2.0)


@fx
def panel_open() -> F:
    air = sweep("po", 0.75, [(0, 250), (0.45, 1700), (1, 500)], 0.7) * hump(0.75, 0.45, 1.6)
    t = tt(0.75)
    flap = 0.55 + 0.45 * np.sin(2 * np.pi * (9 * t + 12 * t**2))
    paper = crackle("po", 0.75, 520, 900, 4600, hump(0.75, 0.5)) * flap
    hit_ = mix((0, 1.0, chord("G4 B4 D5 G5", 0.62, 0.9, "tpt", "sus", "po")), (0, 1.1, chord("G2 D3 B3", 0.62, 0.9, "tbn", "sus", "pol")), (0, 0.9, drum("timp43", 3)[:SR]), (0, 0.35, drum("crash", 3, 2)[: int(1.1 * SR)] * np.linspace(1, 0, int(1.1 * SR))))
    return eqp(verb(mix((0, 0.8, air * flap), (0, 0.20, paper), (0.34, 0.75, hit_)), 0.35, 0.9, 0.4), band("pk", 3000, 0.7, -2.5))


@fx
def page_turn() -> F:
    d = 0.46
    t = tt(d)
    return eqp(mix((0, 0.8, sweep("pt", d, [(0, 700), (0.45, 2100), (1, 900)], 0.7) * hump(d, 0.42, 1.5) * (0.7 + 0.3 * np.sin(2 * np.pi * 23 * t))), (0.02, 0.28, crackle("pt", d - 0.05, 700, 900, 4200, hump(d - 0.05, 0.45))),
                   (0.33, 0.45, noise("ptl", 0.09, band("bp", 420, 0.7)) * ad(0.09, 0.004, 0.018))), band("lp", 6000), band("pk", 3200, 0.8, -3))


@fx
def erase() -> F:
    """One second, circular: four strokes of rubber on paper."""
    n = SR
    r = rng("erase")
    u = np.arange(n) / n
    stroke = np.abs(np.sin(2 * np.pi * 2 * u)) ** 0.8
    direction = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 2 * u))
    direction = eq(direction, band("lp", 60))
    nz = r.standard_normal(n)
    a = eq(nz, band("bp", 950, 1.1), band("lp", 2600)) * direction + eq(nz, band("bp", 640, 1.1), band("lp", 2200)) * (1 - direction)
    grit = eq(np.where(r.random(n) < 0.006, r.normal(0, 1, n), 0), band("bp", 1500, 1.0))
    rub = np.tanh(3 * np.sin(2 * np.pi * 146 * u + 2.2 * np.sin(2 * np.pi * 4 * u)))
    x = a / a.std() + 0.35 * grit / grit.std() + 0.10 * eq(rub, band("bp", 420, 1.2)) / 0.5
    return np.asarray(eq(x * (0.12 + 0.88 * stroke), band("hp", 180)))


# ------------------------------------------------------------ big things

def debris(key: str, dur: float) -> F:
    return eqp(crackle(key, dur, 230, 250, 2600, ad(dur, 0.02, dur / 3.5)), band("lp", 3600))


@fx
def explosion() -> F:
    d = 1.1
    body = noise("ex", d, band("lp", 1900), band("hp", 160)) * ad(d, 0.003, 0.14) + 0.7 * noise("ex2", d, band("lp", 380)) * ad(d, 0.03, 0.26)
    return loud(eqp(verb(np.tanh(1.5 * mix((0, 0.9, boom(d, 150, 40, 0.18, 2.4)), (0, 1.8, body), (0.05, 0.45, debris("ex", 0.9)))), 0.3, 1.0, 0.35), band("lp", 5000), band("hp", 30)), 1.8)


@fx
def ult() -> F:
    rise = mix((0, 0.5, sweep("ur", 0.42, [(0, 250), (1, 3000)], 0.8) * np.linspace(0, 1, int(0.42 * SR)) ** 2), (0, 0.6, chord("E3 B3 D4", 0.40, 0.8, "tbn", "swell", "ur")))
    blast = mix((0, 1.4, boom(1.6, 170, 33, 0.40, 2.8)), (0, 0.9, noise("ub", 1.4, band("lp", 2000)) * ad(1.4, 0.003, 0.18)), (0, 0.9, chord("E4 G#4 D5 G5 B5", 0.95, 1.0, "tpt", "fall", "u1")),
                (0, 1.1, chord("E2 B2 E3 G#3", 1.0, 1.0, "tbn", "fall", "u2")), (0, 0.55, drum("crash", 3, 0)), (0, 0.8, drum("timp40", 3)), (0.12, 0.5, boom(0.8, 90, 40, 0.2)), (0.1, 0.18, debris("ult", 1.4)),
                (0.05, 0.35, run("E5 G5 B5 D6 E6 G6 B6", 0.05, 0.6, 0.7)))
    return loud(eqp(verb(mix((0, 0.8, rise), (0.41, 1, blast * np.interp(tt(len(blast) / SR + 0.001)[: len(blast)], [0, 0.25, 1.4], [1.25, 1.0, 0.55]))), 0.35, 1.5, 0.7), band("pk", 3000, 0.7, -3), band("hp", 28)), 3.6)


@fx
def ult_ready() -> F:
    return eqp(verb(mix((0, 0.8, run("E4 B4 D5 E5 B5 D6 E6", 0.06, 0.5, 0.75, 0.3)), (0.05, 0.6, chord("E4 B4 E5", 0.62, 0.7, "tpt", "swell", "ur1")), (0.0, 0.25, sweep("urd", 0.5, [(0, 400), (1, 2600)], 0.9) * hump(0.5, 0.85))),
                    0.4, 1.0, 0.4), band("pk", 3000, 0.7, -3))


@fx
def boss_intro() -> F:
    r = rng("bi")
    parts: list[tuple[float, float, F]] = []
    seq = ((0.0, "F2", 0.20), (0.24, "C3", 0.10), (0.36, "Eb3", 0.36), (0.75, "D3", 0.10), (0.87, "C3", 0.10), (1.0, "B2", 1.35))
    for at, nm, d in seq:
        st = "stab" if d < 0.15 else "swell" if d > 1 else "sus"
        for k in range(2):
            parts += [(at + 0.004 * k, 1.0, brass(midi(nm) + r.normal(0, 0.05), d, 1.0, r, "btb", st)), (at + 0.005 * k, 0.8, brass(midi(nm) + 12 + r.normal(0, 0.05), d, 0.95, r, "tbn", st))]
    parts += [(1.0, 0.8, chord("F4 B4 E5 Ab5", 1.35, 0.95, "tpt", "swell", "bi")), (1.0, 0.9, boom(1.2, 110, 41, 0.35)), (0, 0.8, drum("timp41", 3)), (1.0, 1.0, drum("timp35", 3)), (1.0, 0.5, drum("crash", 3, 1)),
              (1.0, 0.8, mix(*[(0, 1, organ(m, 1.4, 1, r, "888800006", 0.0)) for m in (41, 53, 59, 64, 68)])), (0.36, 0.5, drum("snare", 3, 1)), (0.9, 0.35, drum("snare", 2, 2))]
    return eqp(verb(np.tanh(0.8 * mix(*parts)), 0.35, 1.4, 0.6), band("pk", 3000, 0.7, -3))


@fx
def boss_slam() -> F:
    return loud(eqp(verb(np.tanh(1.5 * mix((0, 1.1, boom(0.9, 120, 38, 0.17, 2.8)), (0, 1.6, noise("bs", 0.4, band("lp", 1500), band("hp", 130)) * ad(0.4, 0.002, 0.07)), (0.04, 0.60, debris("bs", 0.8)), (0.09, 0.4, boom(0.4, 80, 42, 0.08)))), 0.25, 0.9, 0.3),
                    band("lp", 3800), band("hp", 28)), 2.2)


@fx
def boss_shot() -> F:
    t = tt(0.32)
    f = 95 + 250 * np.exp(-t / 0.05)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph + 2.4 * np.exp(-t / 0.07) * np.sin(2.01 * ph)) * ad(0.32, 0.005, 0.085)
    return eqp(verb(mix((0, 1, x), (0, 0.4, noise("bsh", 0.1, band("bp", 600, 0.7)) * ad(0.1, 0.004, 0.02))), 0.25, 0.5, 0.12), band("lp", 2400))


@fx
def pencil() -> F:
    d = 0.24
    e = hump(d, 0.3, 1.2)
    grain = crackle("pcl", d, 2600, 700, 3000, e)
    return eqp(sweep("pcl", d, [(0, 2100), (1, 750)], 1.5) * e * 0.8 + 0.6 * grain + 0.25 * noise("pcl2", d, band("bp", 260, 1.2)) * e, band("lp", 3600), band("pk", 3000, 0.8, -4))


@fx
def revive() -> F:
    back = drum("crash", 3, 1)[: int(0.55 * SR)][::-1] * np.linspace(0, 1, int(0.55 * SR)) ** 1.5
    beat = mix((0, 1, boom(0.18, 95, 50, 0.045)), (0.16, 0.8, boom(0.18, 85, 48, 0.045)))
    return eqp(verb(mix((0, 0.9, beat), (0.12, 0.3, back), (0.60, 0.9, run("E4 B4 D5 E5 G#5 B5 E6", 0.06, 0.7, 0.7)), (0.62, 0.85, chord("E4 G#4 B4 E5", 0.85, 0.85, "tpt", "sus", "rv")), (0.62, 0.95, chord("E2 B2 E3", 0.85, 0.85, "tbn", "sus", "rvl")),
                          (0.62, 0.7, drum("timp40", 3)), (0.62, 0.25, drum("crash", 2, 2)[:SR] * np.linspace(1, 0, SR))), 0.4, 1.2, 0.5), band("pk", 3000, 0.7, -3))


# ------------------------------------------------------------ interface

def wood(f: float, dur: float = 0.06) -> F:
    t = tt(dur)
    return np.asarray((np.sin(2 * np.pi * f * t) * np.exp(-t / 0.010) + 0.4 * np.sin(2 * np.pi * f * 2.7 * t) * np.exp(-t / 0.004)) * np.clip(t / 0.001, 0, 1))


@fx
def ui_move() -> F:
    return soft(wood(640, 0.055), 2600)


@fx
def ui_select() -> F:
    return eqp(mix((0, 0.6, wood(560)), (0.004, 0.8, vibes(76, 0.05, 0.7, rng("us1"), 0.2)[: int(0.2 * SR)] * np.linspace(1, 0, int(0.2 * SR))), (0.055, 0.9, vibes(83, 0.08, 0.75, rng("us2"), 0.2)[: int(0.28 * SR)] * np.linspace(1, 0, int(0.28 * SR)))), band("lp", 3600))


@fx
def ui_back() -> F:
    return eqp(mix((0, 0.6, wood(480)), (0.004, 0.8, vibes(76, 0.05, 0.6, rng("ub1"), 0.15)[: int(0.16 * SR)] * np.linspace(1, 0, int(0.16 * SR))), (0.055, 0.9, vibes(69, 0.06, 0.7, rng("ub2"), 0.15)[: int(0.24 * SR)] * np.linspace(1, 0, int(0.24 * SR)))), band("lp", 2800))


@fx
def buy() -> F:
    keys = mix((0, 0.8, wood(420)), (0.05, 0.6, wood(700)), (0, 0.35, noise("bk", 0.05, band("bp", 900, 0.8)) * ad(0.05, 0.001, 0.010)))
    ring = mix((0, 0.8, vibes(88, 0.35, 0.8, rng("b1"), 0.4)), (0.0, 0.5, vibes(92, 0.35, 0.7, rng("b2"), 0.4)), (0.0, 0.05, metal(77, 0.4, 3800, 8000, 20, 0.35, 0.0)))
    drawer = mix((0, 1, boom(0.14, 160, 85, 0.03)), (0, 0.4, crackle("coins", 0.22, 110, 1500, 3800, ad(0.22, 0.01, 0.06))))
    return eqp(verb(mix((0, 0.9, keys), (0.11, 0.9, ring), (0.13, 0.7, drawer)), 0.25, 0.6, 0.2), band("pk", 3000, 0.8, -3))


# ------------------------------------------------------------ output

def finish(name: str, x: F) -> F:
    if name == "erase":
        x = x - x.mean()
        return np.asarray(x / np.abs(x).max() * db(-3))
    x = eqp(x, band("hp", 24))
    env = np.abs(x) / np.abs(x).max()
    first = max(0, int(np.argmax(env > 0.004)) - 20)
    last = len(env) - int(np.argmax(env[::-1] > 0.0025))
    if name == "panel_warn":
        first, last = 0, len(x)
    x = x[first:last].copy()
    x -= x.mean()
    i, o = 24, min(500, len(x) // 5)
    x[:i] *= np.linspace(0, 1, i)
    x[-o:] *= np.cos(np.linspace(0, np.pi / 2, o)) ** 2
    return np.asarray(x / np.abs(x).max() * db(-3))


if __name__ == "__main__":
    for nm in sys.argv[1:] or list(FX):
        write_wav(OUT / "sfx" / f"{nm}.wav", finish(nm, FX[nm]()))
    print(len(FX), "effects defined")
