"""Splash Page synth: voices, circular effects and mastering. Everything is synthesised, no samples.

Tracks are circular buffers. Notes wrap past the end and every effect is computed circularly,
so a loop has no seam by construction.
"""
from __future__ import annotations

import functools
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
import numpy.typing as npt
from numba import njit
from scipy import fft as sfft
from scipy.ndimage import convolve1d, minimum_filter1d

F = npt.NDArray[np.float64]
SR = 44100
OUT = Path(__file__).resolve().parents[2] / "assets" / "audio"

_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi(name: str) -> int:
    pc = _PC[name[0]]
    i = 1
    while name[i] in "#b":
        pc += 1 if name[i] == "#" else -1
        i += 1
    return pc + 12 * (int(name[i:]) + 1)


def hz(m: float) -> float:
    return float(440.0 * 2 ** ((m - 69) / 12))


def rng(*key: object) -> np.random.Generator:
    h = 2166136261
    for ch in repr(key).encode():
        h = ((h ^ ch) * 16777619) & 0xFFFFFFFF
    return np.random.default_rng(h)


def tt(dur: float) -> F:
    return np.arange(int(dur * SR)) / SR


def db(x: float) -> float:
    return float(10 ** (x / 20))


# ---------------------------------------------------------------- filters (circular, zero seam)

Band = tuple[str, float, float, float]  # kind, freq, q, gain dB


def _response(n: int, bands: tuple[Band, ...]) -> npt.NDArray[np.complex128]:
    z = np.exp(-2j * np.pi * np.arange(n // 2 + 1) / n)
    h = np.ones(n // 2 + 1, dtype=np.complex128)
    for kind, f, q, g in bands:
        w = 2 * np.pi * min(f, SR * 0.49) / SR
        a, c = np.sin(w) / (2 * q), np.cos(w)
        amp = 10 ** (g / 40)
        s = 2 * np.sqrt(amp) * a
        if kind == "lp":
            b, d = [(1 - c) / 2, 1 - c, (1 - c) / 2], [1 + a, -2 * c, 1 - a]
        elif kind == "hp":
            b, d = [(1 + c) / 2, -(1 + c), (1 + c) / 2], [1 + a, -2 * c, 1 - a]
        elif kind == "bp":
            b, d = [a, 0, -a], [1 + a, -2 * c, 1 - a]
        elif kind == "pk":
            b, d = [1 + a * amp, -2 * c, 1 - a * amp], [1 + a / amp, -2 * c, 1 - a / amp]
        elif kind == "ls":
            b = [amp * ((amp + 1) - (amp - 1) * c + s), 2 * amp * ((amp - 1) - (amp + 1) * c), amp * ((amp + 1) - (amp - 1) * c - s)]
            d = [(amp + 1) + (amp - 1) * c + s, -2 * ((amp - 1) + (amp + 1) * c), (amp + 1) + (amp - 1) * c - s]
        elif kind == "hs":
            b = [amp * ((amp + 1) + (amp - 1) * c + s), -2 * amp * ((amp - 1) + (amp + 1) * c), amp * ((amp + 1) + (amp - 1) * c - s)]
            d = [(amp + 1) - (amp - 1) * c + s, 2 * ((amp - 1) - (amp + 1) * c), (amp + 1) - (amp - 1) * c - s]
        else:
            raise ValueError(kind)
        h *= (b[0] + b[1] * z + b[2] * z * z) / (d[0] + d[1] * z + d[2] * z * z)
    return h


def band(kind: str, f: float, q: float = 0.707, g: float = 0.0) -> Band:
    return (kind, f, q, g)


def eq(x: F, *bands: Band) -> F:
    """Circular EQ on the last axis."""
    n = x.shape[-1]
    return np.asarray(sfft.irfft(sfft.rfft(x, axis=-1) * _response(n, bands), n, axis=-1))


def eqp(x: F, *bands: Band, pad: float = 0.05) -> F:
    """EQ for one-shots: zero-padded so ringing does not wrap."""
    n = x.shape[-1]
    m = sfft.next_fast_len(n + int(pad * SR) + 512)
    y = np.zeros(m)
    y[:n] = x
    return eq(y, *bands)[:n]


def convolve_circ(x: F, ir: F) -> F:
    """Stereo or mono x (.., N) with ir (2, M); returns (2, N), circular."""
    n = x.shape[-1]
    if ir.shape[-1] > n:
        ir = ir[:, :n]
    return np.asarray(sfft.irfft(sfft.rfft(x, axis=-1) * sfft.rfft(ir, n, axis=-1), n, axis=-1))


@functools.lru_cache(maxsize=None)
def room_ir(t60: float = 1.1, predelay: float = 0.012, bright: float = 0.6, seed: int = 1) -> F:
    r = rng("room", seed)
    n = int((t60 * 1.3 + predelay) * SR)
    t = np.arange(n) / SR
    out = np.zeros((2, n))
    edges = [(120, 1.05), (400, 1.0), (1200, 0.9), (3000, 0.68), (6500, 0.42), (11000, 0.25)]
    for ch in range(2):
        noise = r.standard_normal(n)
        for i, (fc, k) in enumerate(edges):
            g = 1.0 if i < 3 else bright ** (i - 2)
            out[ch] += eq(noise, band("bp", fc, 0.8)) * np.exp(-6.91 * t / (t60 * k)) * g
        out[ch] *= 1 - np.exp(-t / 0.012)
        for _ in range(9):
            p = int(r.uniform(0.004, 0.045) * SR)
            out[ch, p] += r.choice([-1, 1]) * 2.4 * np.exp(-p / SR / 0.03)
    pre = int(predelay * SR)
    out = np.concatenate([np.zeros((2, pre)), out[:, : n - pre]], axis=1)
    return np.asarray(eq(out, band("hp", 140)) / np.sqrt((out**2).sum(axis=1).mean()))


@functools.lru_cache(maxsize=None)
def spring_ir(decay: float = 0.74, fc: float = 4300.0) -> F:
    """Dispersive spring tank: a train of chirps that smear as they bounce."""
    n = 3 * SR
    f = np.arange(n // 2 + 1) * SR / n
    fx = np.minimum(f / fc, 0.985)
    r = rng("spring")
    out = np.zeros((2, n))
    for ch, tds in enumerate([(0.0331, 0.0412), (0.0347, 0.0398)]):
        h = np.zeros(n // 2 + 1, dtype=np.complex128)
        for td in tds:
            wob = np.interp(f, np.linspace(0, SR / 2, 300), np.cumsum(r.normal(0, 0.22, 300)))
            phi = 2 * np.pi * td * fc * np.arcsin(fx) + wob
            rr = decay * (1 - 0.35 * fx**2)
            h += np.exp(-1j * phi) / (1 - rr * np.exp(-2j * phi))
        h *= (f < fc) * _response(n, (band("hp", 220), band("lp", 3700)))
        out[ch] = sfft.irfft(h, n)
    out *= np.concatenate([np.ones(n - SR // 2), np.linspace(1, 0, SR // 2)])
    return np.asarray(out / np.sqrt((out**2).sum(axis=1).mean()))


def smooth_env(x: F, ms: float) -> F:
    """Circular one-sided exponential RMS follower."""
    n = x.shape[-1]
    k = np.exp(-np.arange(n) / (ms * SR / 1000))
    k /= k.sum()
    p = sfft.irfft(sfft.rfft(x * x) * sfft.rfft(k), n)
    return np.asarray(np.sqrt(np.maximum(p, 1e-12)))


def compress(x: F, thr_db: float, ratio: float, ms: float = 60.0) -> F:
    e = 20 * np.log10(smooth_env(np.sqrt((x**2).mean(axis=0)), ms) + 1e-9)
    over = np.maximum(e - thr_db, 0)
    return np.asarray(x * 10 ** (-(over * (1 - 1 / ratio)) / 20))


def limit(x: F, ceil_db: float = -1.5, look_ms: float = 4.0) -> F:
    c = db(ceil_db)
    n = x.shape[-1]
    up = sfft.irfft(sfft.rfft(x, axis=-1), 2 * n, axis=-1) * 2
    pk = np.abs(up).max(axis=0).reshape(-1, 2).max(axis=1)
    g = np.minimum(1, c / np.maximum(pk, 1e-9))
    w = int(look_ms * SR / 1000) | 1
    g = minimum_filter1d(g, w, mode="wrap")
    h = np.hanning(w + 2)[1:-1]
    return np.asarray(x * convolve1d(g, h / h.sum(), mode="wrap"))


def lufs(x: F) -> float:
    """Integrated loudness (BS.1770, gated) for (2, N)."""
    y = eq(np.atleast_2d(x), band("hs", 1681.97, 0.7072, 4.0), band("hp", 38.135, 0.5003))
    b, h = int(0.4 * SR), int(0.1 * SR)
    p = np.cumsum(np.concatenate([[0], (y**2).sum(axis=0)]))
    i = np.arange(0, max(1, y.shape[-1] - b), h)
    ms = (p[np.minimum(i + b, len(p) - 1)] - p[i]) / b
    if np.atleast_2d(x).shape[0] == 1:
        ms = ms * 2
    l = -0.691 + 10 * np.log10(np.maximum(ms, 1e-12))
    keep = l > -70
    rel = -0.691 + 10 * np.log10(ms[keep].mean()) - 10
    return float(-0.691 + 10 * np.log10(ms[keep & (l > rel)].mean()))


# ---------------------------------------------------------------- mixing

class Track:
    def __init__(self, n: int) -> None:
        self.n = n
        self.buf = np.zeros((2, n))

    def add(self, t: float, sig: F, gain: float = 1.0, pan: float = 0.0) -> None:
        p0 = int(round(t * SR))
        th = (np.clip(pan, -1, 1) + 1) * np.pi / 4
        for ch, g in enumerate((np.cos(th) * 1.414, np.sin(th) * 1.414)):
            pos = p0 % self.n
            i = 0
            while i < len(sig):
                m = min(len(sig) - i, self.n - pos)
                self.buf[ch, pos : pos + m] += sig[i : i + m] * gain * g
                i += m
                pos = 0


# ---------------------------------------------------------------- strings

@njit(cache=True)
def _ks(exc: F, per: F, damp: float, rho: float, rel_at: int, rel_rho: float, n: int) -> F:
    size = 8192
    line = np.zeros(size)
    out = np.zeros(n)
    prev = 0.0
    dc_x = 0.0
    dc_y = 0.0
    for i in range(n):
        d = per[i] - damp
        k = int(d)
        fr = d - k
        # cubic Lagrange read, centred
        a = line[(i - k + 1) % size]
        b = line[(i - k) % size]
        c = line[(i - k - 1) % size]
        e = line[(i - k - 2) % size]
        v = (-fr * (fr - 1) * (fr - 2) / 6) * a + ((fr + 1) * (fr - 1) * (fr - 2) / 2) * b
        v += (-(fr + 1) * fr * (fr - 2) / 2) * c + ((fr + 1) * fr * (fr - 1) / 6) * e
        y = (1 - damp) * v + damp * prev
        prev = v
        g = rho if i < rel_at else rho + (rel_rho - rho) * min(1.0, (i - rel_at) / 1100)
        y *= g
        if i < len(exc):
            y += exc[i]
        z = y - dc_x + 0.9995 * dc_y
        dc_x = y
        dc_y = z
        line[i % size] = z
        out[i] = z
    return out


def pluck(m: float, dur: float, vel: float, r: np.random.Generator, bright: float = 0.6, t60: float = 3.0,
          pos: float = 0.18, damp: float = 0.12, slide: float = 0.0, slide_t: float = 0.09, tail: float = 0.25,
          bend: float = 0.0, vib: float = 0.0) -> F:
    """Karplus-Strong string. slide: semitones it starts from. bend: semitones reached late in the note."""
    f0 = hz(m)
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    cents = slide * np.clip(1 - t / slide_t, 0, 1) ** 1.5 + 0.10 * vel * np.exp(-t / 0.03)
    if bend:
        cents = cents + bend * np.clip((t - 0.06) / 0.12, 0, 1)
    if vib:
        cents = cents + vib * np.sin(2 * np.pi * 5.6 * t) * np.clip((t - 0.18) / 0.2, 0, 1)
    per = SR / (f0 * 2 ** (cents / 12))
    p = int(SR / f0)
    noise = r.uniform(-1, 1, p)
    tri = np.interp(np.arange(p) / p, [0, pos, 1], [0, 1, 0]) * 2 - 1
    exc = 0.55 * noise + 0.75 * tri
    q = int(max(1, pos * p))
    exc = exc - 0.85 * np.roll(exc, q)
    b = np.clip(bright * (0.55 + 0.45 * vel), 0.03, 0.98)
    for i in range(2):
        exc = _onepole(exc, float(b))
    exc *= 1 / (np.sqrt((exc**2).mean()) + 1e-9) * 0.35
    exc[: p // 8 + 1] *= np.linspace(0, 1, p // 8 + 1)
    rho = 10 ** (-3 / (f0 * t60))
    out = _ks(exc, per, damp, rho, int(dur * SR), 10 ** (-3 / (f0 * 0.16)), n)
    out[-400:] *= np.linspace(1, 0, 400)
    return np.asarray(out * vel)


@njit(cache=True)
def _onepole(x: F, a: float) -> F:
    y = np.zeros(len(x))
    s = 0.0
    for _ in range(2):  # periodic warm-up
        for i in range(len(x)):
            s += a * (x[i] - s)
            y[i] = s
    return y


def bass_note(m: float, dur: float, vel: float, r: np.random.Generator, pick: float = 0.25, slide: float = 0.0) -> F:
    """Upright-ish (pick low) or picked electric (pick high) bass."""
    s = pluck(m, dur, vel, r, bright=0.12 + 0.5 * pick, t60=1.5 + 1.2 * pick, pos=0.24 - 0.1 * pick,
              damp=0.32 - 0.14 * pick, slide=slide, slide_t=0.07, tail=0.12)
    t = np.arange(len(s)) / SR
    f = hz(m)
    env = np.exp(-t / 0.55) * np.clip(t / 0.006, 0, 1) * np.clip((dur + 0.06 - t) / 0.06, 0, 1)
    body = 0.75 * np.sin(2 * np.pi * f * t + 0.9 * np.exp(-t / 0.12) * np.sin(2 * np.pi * f * t)) * env
    thump = np.sin(2 * np.pi * (70 * t + 2.2 * (1 - np.exp(-t / 0.012)))) * np.exp(-t / 0.028)
    return np.asarray(s * 0.8 + vel * (0.42 * body + 0.18 * thump))


# ---------------------------------------------------------------- brass

@njit(cache=True)
def _harm(ph: F, amp: F, alpha: F, form: F) -> F:
    """Sum of cosines k*ph with amplitude exp(-k*alpha)*form[k], Chebyshev recurrence."""
    n = len(ph)
    out = np.zeros(n)
    kk = len(form)
    for i in range(n):
        if amp[i] <= 1e-6:
            continue
        c = np.cos(ph[i])
        q = np.exp(-alpha[i])
        c0 = 1.0
        c1 = c
        g = 1.0
        s = 0.0
        for k in range(kk):
            g *= q
            s += g * form[k] * c1
            c2 = 2 * c * c1 - c0
            c0 = c1
            c1 = c2
        out[i] = s * amp[i]
    return out


BRASS = {  # formants (Hz, width, gain), base roll-off
    "tpt": (((1250.0, 700.0, 1.0), (2500.0, 900.0, 0.45)), 0.085, 0.35),
    "tbn": (((560.0, 330.0, 1.0), (1500.0, 700.0, 0.42)), 0.075, 0.45),
    "btb": (((330.0, 230.0, 1.0), (900.0, 500.0, 0.5)), 0.06, 0.55),
    "horn": (((420.0, 260.0, 1.0), (1000.0, 500.0, 0.25)), 0.16, 0.40),
}


def brass(m: float, dur: float, vel: float, r: np.random.Generator, kind: str = "tpt", style: str = "sus",
          vib: float = 0.18, scoop: float = 0.5) -> F:
    """One player. style: sus, stab, fall, swell, shake."""
    forms, roll, flat = BRASS[kind]
    f0 = hz(m)
    tail = 0.09 if style != "fall" else 0.34
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    att = {"stab": 0.014, "sus": 0.028, "fall": 0.018, "swell": 0.05, "shake": 0.025}[style] * (1.3 - 0.4 * vel)
    a = 1 - np.exp(-t / att)
    rel = 1 / (1 + np.exp((t - dur) / 0.011))
    if style == "stab":
        env = a * (0.62 + 0.38 * np.exp(-t / 0.10))
        br = a * (0.62 + 0.45 * np.exp(-t / 0.07))
    elif style == "swell":
        u = np.clip(t / max(dur, 0.01), 0, 1)
        env = a * (0.30 + 0.70 * u**1.6 + 0.35 * np.exp(-t / 0.07))
        br = env.copy()
    else:
        env = a * (0.74 + 0.26 * np.exp(-t / 0.16))
        br = a * (0.66 + 0.36 * np.exp(-t / 0.11)) + 0.05 * np.sin(2 * np.pi * 5.4 * t) * np.clip((t - 0.25) / 0.3, 0, 1)
    if style == "fall":
        rel = 1 / (1 + np.exp((t - dur - 0.14) / 0.045))
    env = env * rel
    br = br * (0.35 + 0.65 * rel)
    drift = np.interp(t, np.arange(0, t[-1] + 0.06, 0.05), r.normal(0, 0.035, len(np.arange(0, t[-1] + 0.06, 0.05))))
    semis = r.normal(0, 0.035) - scoop * np.exp(-t / 0.022) + drift
    vr = r.uniform(5.0, 5.8)
    semis = semis + vib * np.sin(2 * np.pi * vr * t + r.uniform(0, 1)) * np.clip((t - 0.22) / 0.25, 0, 1)
    if style == "shake":
        semis = semis + 0.9 * np.sin(2 * np.pi * 6.6 * t) * np.clip((t - 0.12) / 0.1, 0, 1)
    if style == "fall":
        semis = semis - 9 * np.clip((t - dur * 0.75) / (dur * 0.25 + tail), 0, 1) ** 1.5
    ph = 2 * np.pi * np.cumsum(f0 * 2 ** (semis / 12)) / SR + r.uniform(0, 6.28)
    k = np.arange(1, int(min(44, 13500 / f0)) + 1)
    fk = k * f0
    form = flat + sum(g * np.exp(-0.5 * ((fk - c) / w) ** 2) for c, w, g in forms)
    form = form * np.minimum(1, (13500 - fk) / 4000 + 0.05)
    alpha = roll * (f0 / 233) ** 0.35 + 0.62 * np.clip(1 - br * (0.55 + 0.5 * vel), 0, 1) ** 1.25
    x = _harm(ph, env, alpha, np.asarray(form, dtype=np.float64))
    x /= np.sqrt((form**2 * np.exp(-2 * k * (roll + 0.16))).sum() / 2) + 1e-9
    noise = eqp(r.standard_normal(n), band("bp", min(5000.0, 3.2 * f0), 0.9))
    x += noise * (0.05 * np.exp(-t / 0.03) + 0.007) * env
    x[-200:] *= np.linspace(1, 0, 200)
    return np.asarray(x * 0.25 * (0.35 + 0.65 * vel))


# ---------------------------------------------------------------- keys and mallets

def organ(m: float, dur: float, vel: float, r: np.random.Generator, bars: str = "888000000", perc: float = 0.4) -> F:
    ratios = (0.5, 1.498, 1.0, 2.0, 2.997, 4.0, 5.04, 5.994, 8.0)
    n = int((dur + 0.03) * SR)
    t = np.arange(n) / SR
    f = hz(m)
    x = np.zeros(n)
    for i, (d, q) in enumerate(zip(bars, ratios)):
        lv = int(d)
        if not lv or f * q > 9000:
            continue
        on = r.uniform(0, 0.004)  # contacts close one after another
        g = db((lv - 8) * 3.0)
        w = 2 * np.pi * f * q * t + r.uniform(0, 6.28)
        x += g * (np.sin(w) + 0.03 * np.sin(2 * w) + 0.015 * np.sin(3 * w)) * np.clip((t - on) / 0.0025, 0, 1)
    if perc:
        x += perc * 1.6 * np.sin(2 * np.pi * f * 2.997 * t) * np.exp(-t / 0.11) * np.clip(t / 0.002, 0, 1)
    x += 0.16 * eqp(r.standard_normal(n), band("bp", 2200, 0.7)) * np.exp(-t / 0.004)
    x *= np.clip((dur - t) / 0.008 + 1, 0, 1)
    return np.asarray(x * 0.13 * (0.6 + 0.4 * vel))


def leslie(x: F, rate_hz: float, depth: float = 1.0) -> F:
    """Mono in, stereo out: rotary doppler plus tremolo. Rate is snapped so the loop holds whole turns."""
    n = len(x)
    cyc = max(1, round(rate_hz * n / SR))
    ph = 2 * np.pi * cyc * np.arange(n) / n
    lo = eq(x, band("lp", 750))
    hi = x - lo
    idx = np.arange(n, dtype=np.float64)
    out = np.zeros((2, n))
    for ch, off in enumerate((0.0, 1.9)):
        for sig, dd, ad, p in ((hi, 14.0, 0.34, ph + off), (lo, 5.0, 0.16, ph * 1.0 + off + 0.7)):
            pos = idx - (30 + depth * dd * (1 + np.sin(p)))
            i0 = np.floor(pos).astype(np.int64)
            fr = pos - i0
            v = sig[i0 % n] * (1 - fr) + sig[(i0 + 1) % n] * fr
            out[ch] += v * (1 - depth * ad * (0.5 + 0.5 * np.cos(p)))
    return out


def vibes(m: float, dur: float, vel: float, r: np.random.Generator, hard: float = 0.4) -> F:
    f = hz(m)
    t60 = 3.4 * (440 / f) ** 0.4
    ring = dur + 0.35
    n = int(min(t60, ring + 0.3) * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) * np.exp(-6.9 * t / t60)
    x += 0.30 * (0.4 + hard) * vel * np.sin(2 * np.pi * f * 3.984 * t + 0.4) * np.exp(-6.9 * t / (t60 * 0.24))
    x += 0.14 * hard * vel * np.sin(2 * np.pi * f * 10.2 * t) * np.exp(-6.9 * t / 0.12) * (f * 10.2 < 12000)
    x += 0.10 * np.sin(2 * np.pi * f * 2.003 * t) * np.exp(-6.9 * t / (t60 * 0.5))
    x += 0.16 * eqp(r.standard_normal(n), band("bp", 900 + 900 * hard, 0.8)) * np.exp(-t / 0.006)
    x *= np.clip(t / 0.0015, 0, 1) * np.where(t < ring, 1, np.exp(-(t - ring) / 0.07))
    x[-300:] *= np.linspace(1, 0, 300)
    return np.asarray(x * 0.3 * vel)


def bell(m: float, dur: float, vel: float) -> F:
    """Tubular bell."""
    f = hz(m)
    t = tt(dur)
    parts = ((0.5, 0.35, 1.2), (1.0, 0.8, 1.0), (1.51, 0.55, 0.8), (2.0, 0.9, 0.9), (2.74, 0.5, 0.55), (3.76, 0.35, 0.4), (4.9, 0.2, 0.25))
    x = sum(a * np.sin(2 * np.pi * f * q * t * (1 + 0.0007 * i) + i) * np.exp(-6.9 * t / (dur * d)) for i, (q, a, d) in enumerate(parts))
    return np.asarray(x * 0.13 * vel * np.clip(t / 0.002, 0, 1) * np.clip((dur - t) / 0.05, 0, 1))


def theremin(notes: list[tuple[float, float, float]], glide: float = 0.055, vib: float = 0.32) -> tuple[float, F]:
    """One continuous voice through (start s, dur s, midi) notes. Returns start time and signal."""
    t0 = notes[0][0]
    end = notes[-1][0] + notes[-1][1]
    n = int((end - t0 + 0.25) * SR)
    t = np.arange(n) / SR + t0
    target = np.full(n, notes[0][2], dtype=np.float64)
    gate = np.zeros(n)
    for s, d, m in notes:
        target[t >= s] = m
        gate[(t >= s - 0.01) & (t < s + d)] = 1
    pitch = _onepole_run(target, 1 / (glide * SR * 0.5))
    env = _onepole_run(gate, 1 / (0.045 * SR))
    v = vib * np.sin(2 * np.pi * 6.0 * t) * (0.5 + 0.5 * env)
    ph = 2 * np.pi * np.cumsum(440 * 2 ** ((pitch + v - 69) / 12)) / SR
    x = np.sin(ph) + 0.33 * np.sin(2 * ph + 0.3) + 0.16 * np.sin(3 * ph) + 0.06 * np.sin(4 * ph) + 0.03 * np.sin(5 * ph)
    return t0, np.asarray(x * env * 0.2)


@njit(cache=True)
def _onepole_run(x: F, a: float) -> F:
    y = np.zeros(len(x))
    s = x[0]
    s2 = x[0]
    for i in range(len(x)):
        s += a * (x[i] - s)
        s2 += a * (s - s2)
        y[i] = s2
    return y


# ---------------------------------------------------------------- drums (cached round robins)

def _noise(r: np.random.Generator, n: int, *b: Band) -> F:
    return eqp(r.standard_normal(n), *b)


@functools.lru_cache(maxsize=None)
def metal(seed: int, dur: float, lo: float, hi: float, count: int, t60: float, tilt: float) -> F:
    """Cymbal body: dense inharmonic partials with frequency-dependent decay."""
    r = rng("metal", seed)
    t = tt(dur)
    fs = np.exp(r.uniform(np.log(lo), np.log(hi), count))
    return _metal(t, fs, r.uniform(0, 6.28, count), (fs / lo) ** tilt * r.uniform(0.3, 1, count),
                  6.9 / (t60 * np.minimum(1.4, (2500 / fs) ** 0.45) * r.uniform(0.5, 1.2, count))) / np.sqrt(count)


@njit(cache=True)
def _metal(t: F, fs: F, ph: F, a: F, dec: F) -> F:
    out = np.zeros(len(t))
    for j in range(len(fs)):
        # rotating phasor recurrence
        w = 2 * np.pi * fs[j] / 44100
        cr = np.cos(w) * np.exp(-dec[j] / 44100)
        ci = np.sin(w) * np.exp(-dec[j] / 44100)
        re = np.cos(ph[j]) * a[j]
        im = np.sin(ph[j]) * a[j]
        for i in range(len(t)):
            out[i] += im
            re, im = re * cr - im * ci, re * ci + im * cr
    return out


@functools.lru_cache(maxsize=None)
def drum(name: str, v: int = 2, rr: int = 0) -> F:
    """v = velocity layer 0..3 (timbre), rr = round robin. Peak about 1 at v=3."""
    r = rng(name, v, rr)
    vel = (0.28, 0.5, 0.75, 1.0)[v]
    j = float(r.uniform(0.98, 1.02))
    if name.startswith("bongo"):
        j = float(r.uniform(0.955, 1.045))
    if name == "kick":
        t = tt(0.34)
        ph = 2 * np.pi * (52 * j * t + 1.55 * (1 - np.exp(-t / 0.018)) + 0.35 * (1 - np.exp(-t / 0.004)))
        x = np.sin(ph) * np.exp(-t / 0.085) + 0.16 * vel * _noise(r, len(t), band("lp", 3200), band("hp", 500)) * np.exp(-t / 0.006)
        x += 0.25 * np.sin(2 * np.pi * 108 * t) * np.exp(-t / 0.05)
        x = np.tanh(1.5 * x) * 0.85
    elif name == "snare":
        t = tt(0.30)
        w = _noise(r, len(t), band("hp", 900), band("pk", 3600, 0.7, 3), band("lp", 8500))
        body = np.sin(2 * np.pi * (188 * j * t + 0.5 * (1 - np.exp(-t / 0.008)))) * np.exp(-t / 0.05)
        body += 0.55 * np.sin(2 * np.pi * 331 * j * t) * np.exp(-t / 0.034) + 0.25 * np.sin(2 * np.pi * 512 * t) * np.exp(-t / 0.02)
        x = 0.62 * body + w * (0.30 * np.exp(-t / 0.013) * vel + 0.26 * np.exp(-t / (0.045 + 0.035 * vel)))
        x = np.tanh(1.3 * x)
    elif name == "rim":
        t = tt(0.09)
        x = np.sin(2 * np.pi * 1680 * j * t) * np.exp(-t / 0.007) + 0.7 * np.sin(2 * np.pi * 410 * t) * np.exp(-t / 0.014)
        x += 0.4 * _noise(r, len(t), band("bp", 2600, 1)) * np.exp(-t / 0.004)
    elif name == "brush":
        t = tt(0.24)
        x = _noise(r, len(t), band("hp", 700), band("lp", 5200)) * (1 - np.exp(-t / 0.012)) * np.exp(-t / 0.06)
        x += 0.4 * np.sin(2 * np.pi * 195 * j * t) * np.exp(-t / 0.035)
    elif name in ("hat", "hatp", "hato"):
        d, tau = {"hat": (0.09, 0.022), "hatp": (0.07, 0.016), "hato": (0.42, 0.14)}[name]
        t = tt(d)
        x = metal(40 + rr % 4, d, 2600, 15000, 170, 0.5, 0.25)[: len(t)] * 0.55
        x = x + 0.30 * _noise(r, len(t), band("hp", 6200))
        x = eqp(x, band("hp", 4200), band("pk", 3600, 1, -4)) * np.exp(-t / tau) * np.clip(t / 0.0006, 0, 1)
    elif name in ("ride", "ridebell"):
        t = tt(1.7)
        x = metal(60, 1.7, 420, 13000, 260, 1.5, 0.12)[: len(t)] * 0.42 * (0.35 + 0.65 * np.exp(-t / 0.10))
        for q, a in ((2870, 0.26), (3910, 0.16), (5240, 0.07)):
            x = x + a * np.sin(2 * np.pi * q * j * t) * np.exp(-t / 0.05)
        if name == "ridebell":
            for q, a in ((1130, 0.5), (1790, 0.42), (2510, 0.3)):
                x = x + a * np.sin(2 * np.pi * q * t) * np.exp(-t / 0.30)
        x = eqp(x, band("hp", 500), band("pk", 3300, 0.8, -3))
    elif name == "crash":
        t = tt(2.6)
        x = metal(80 + rr % 3, 2.6, 300, 14500, 420, 2.2, 0.08)[: len(t)]
        x = x * (0.35 + 0.65 * np.exp(-t / 0.28)) * (1 - 0.6 * np.exp(-t / 0.006)) + 0.35 * _noise(r, len(t), band("hp", 2500)) * np.exp(-t / 0.09)
        x = eqp(x, band("hp", 280), band("pk", 3400, 0.8, -3))
    elif name in ("tomh", "tomm", "toml"):
        f = {"tomh": 178, "tomm": 128, "toml": 88}[name]
        t = tt(0.55)
        ph = 2 * np.pi * (f * j * t + 1.1 * (1 - np.exp(-t / 0.03)))
        x = np.sin(ph) * np.exp(-t / 0.15) + 0.35 * np.sin(1.59 * ph) * np.exp(-t / 0.07) + 0.18 * np.sin(2.3 * ph) * np.exp(-t / 0.04)
        x += 0.22 * vel * _noise(r, len(t), band("bp", 1400, 0.6)) * np.exp(-t / 0.012)
        x = np.tanh(1.25 * x)
    elif name in ("bongoh", "bongol", "congah", "congal", "bslap"):
        f = {"bongoh": 494, "bongol": 330, "congah": 247, "congal": 165, "bslap": 500}[name]
        t = tt(0.34)
        dec = 0.07 if name[0] == "c" else 0.036
        ph = 2 * np.pi * (f * j * t + 0.35 * vel * (1 - np.exp(-t / 0.012)))
        x = np.sin(ph) * np.exp(-t / dec) + 0.4 * np.sin(1.59 * ph + 1) * np.exp(-t / (dec * 0.45)) + 0.22 * np.sin(2.14 * ph) * np.exp(-t / (dec * 0.3))
        x += (0.8 if name == "bslap" else 0.22) * vel * _noise(r, len(t), band("bp", 1700, 0.8)) * np.exp(-t / 0.007)
        if name == "bslap":
            x *= np.exp(-t / 0.035)
    elif name == "shaker":
        t = tt(0.12)
        x = _noise(r, len(t), band("hp", 5200), band("lp", 11500)) * np.exp(-((t - 0.026) ** 2) / (2 * 0.013**2))
    elif name == "tamb":
        t = tt(0.22)
        x = metal(90 + rr % 3, 0.22, 4200, 13500, 60, 0.35, 0.0)[: len(t)] * (np.exp(-t / 0.045) + 0.5 * np.exp(-((t - 0.02) ** 2) / 5e-5))
    elif name == "snap":
        t = tt(0.16)
        x = _noise(r, len(t), band("bp", 1750 * j, 2.6)) * np.exp(-t / 0.011) * 2.2 + _noise(r, len(t), band("bp", 2700, 1.5)) * np.exp(-t / 0.004)
        x += 0.5 * np.roll(x, int(0.006 * SR)) * np.clip(t / 0.007, 0, 1)
    elif name == "cowbell":
        t = tt(0.28)
        x = (np.sin(2 * np.pi * 562 * t) + 0.8 * np.sin(2 * np.pi * 845 * t) + 0.3 * np.sin(2 * np.pi * 1690 * t)) * np.exp(-t / 0.05)
    elif name.startswith("timp"):
        f = hz(float(name[4:]))
        t = tt(1.5)
        x = sum(a * np.sin(2 * np.pi * f * q * t * (1 + 0.012 * np.exp(-t / 0.05)) + q) * np.exp(-t / d)
                for q, a, d in ((1, 1, 0.42), (1.5, 0.6, 0.34), (1.99, 0.4, 0.26), (2.44, 0.2, 0.2), (0.6, 0.3, 0.05)))
        x = x + 0.25 * _noise(r, len(t), band("lp", 900)) * np.exp(-t / 0.02)
    else:
        raise ValueError(name)
    x = np.asarray(x, dtype=np.float64)
    m = min(60, len(x) // 4)
    x[-m:] *= np.linspace(1, 0, m)
    return x / (np.abs(x).max() + 1e-9) * vel


# ---------------------------------------------------------------- files

def write_wav(path: Path, x: F) -> None:
    x = np.atleast_2d(x)
    path.parent.mkdir(parents=True, exist_ok=True)
    d = rng("dither", path.name).triangular(-1, 0, 1, x.shape) / 32768
    data = np.clip(np.round((x + d) * 32767), -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as f:
        f.setnchannels(x.shape[0])
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(data.T.tobytes())


def write_ogg(path: Path, x: F, quality: int = 6) -> None:
    raw = np.ascontiguousarray(x.T.astype("<f4")).tobytes()
    tmp = Path(tempfile.gettempdir()) / f"splash_page_{path.name}"  # outside the project, so Godot does not import it
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "libvorbis",
                    "-q:a", str(quality), "-map_metadata", "-1", str(tmp)], input=raw, check=True)
    shutil.move(tmp, path)


def read_audio(path: Path, ch: int = 2, af: str = "anull") -> F:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-af", af, "-f", "f32le", "-ac", str(ch), "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype="<f4").astype(np.float64).reshape(-1, ch).T
