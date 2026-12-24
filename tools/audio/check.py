"""Measure the shipped audio files. Usage: python3 check.py [plot_dir]. Exits 1 if a contract check fails."""
from __future__ import annotations

import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

import music
from synth import OUT, SR, F, lufs, read_audio

SFX = ("punch laser zap disc shield stomp inkbomb_throw inkbomb_splat star hit kill hurt leap ult_ready ult ink coin heal levelup longbox_open evolve "
       "plate rescue help panel_warn panel_close panel_open page_turn erase explosion boss_intro boss_slam boss_shot pencil ui_move ui_select ui_back buy revive").split()
LOOPS = ("menu", "run_splash", "run_tight", "boss")
bad: list[str] = []


def need(ok: bool, msg: str) -> None:
    if not ok:
        bad.append(msg)


def ebur(p: Path) -> tuple[float, float, float]:
    t = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    t = t[t.rindex("Summary:"):]
    g = [re.search(k, t) for k in (r"I:\s+(-?[\d.]+)", r"LRA:\s+(-?[\d.]+)", r"Peak:\s+(-?[\d.]+)")]
    if any(m is None for m in g):
        raise RuntimeError(t)
    a, b, c = (float(m.group(1)) for m in g if m)
    return a, b, c


def bands(x: F) -> str:
    """Energy per band in dB relative to the total."""
    s = np.abs(np.fft.rfft(x.mean(axis=0))) ** 2
    f = np.fft.rfftfreq(x.shape[1], 1 / SR)
    e = [10 * np.log10(s[(f >= a) & (f < b)].sum() / s.sum() + 1e-12) for a, b in ((20, 80), (80, 250), (250, 800), (800, 2000), (2000, 5000), (5000, 16000))]
    return " ".join(f"{v:5.1f}" for v in e)


def seam(x: F) -> tuple[float, float]:
    """Loop join judged against the same signal: jump and curvature at the join as a percentile of all joins."""
    y = np.concatenate([x[:, -SR:], x[:, :SR]], axis=1).mean(axis=0)
    d1, d2 = np.abs(np.diff(y)), np.abs(np.diff(y, 2))
    w = slice(SR - 3, SR + 2)
    return float((d1 < d1[SR - 1]).mean() * 100), float((d2 < d2[w].max()).mean() * 100)


def flux(x: F) -> F:
    m = x.mean(axis=0)
    h, n = 256, 1024
    fr = np.lib.stride_tricks.sliding_window_view(np.pad(m, (n // 2, n)), n)[::h][: len(m) // h]
    s = np.log1p(200 * np.abs(np.fft.rfft(fr * np.hanning(n), axis=1)))
    return np.asarray(np.concatenate([[0], np.maximum(np.diff(s, axis=0), 0).sum(axis=1)]))


def beat_phase(fl: F, spb: int) -> tuple[float, float]:
    """Offset (ms) of the onset comb that best fits the eighth grid, and grid contrast."""
    step = spb / 2 / 256
    k = np.arange(int(len(fl) / step) - 1)
    off = np.arange(-step / 2, step / 2, 0.25)
    sc = np.array([np.interp(k * step + o, np.arange(len(fl)), fl).mean() for o in off])
    return float(off[sc.argmax()] * 256 / SR * 1000), float(sc.max() / sc.mean())


def chroma(x: F) -> F:
    s = np.abs(np.fft.rfft(x.mean(axis=0) * np.hanning(x.shape[1]), 1 << 17)) ** 2
    f = np.fft.rfftfreq(1 << 17, 1 / SR)
    keep = (f > 60) & (f < 1400)
    pc = np.round(69 + 12 * np.log2(f[keep] / 440)).astype(int) % 12
    c = np.bincount(pc, weights=np.sqrt(s[keep]), minlength=12)
    return np.asarray(c / c.max())


def harmony(name: str, x: F, spb: int) -> str:
    """Share of chords whose root is a strong pitch class, and mean chord-tone share of the three strongest."""
    song = music.HARMONY[name]
    root = share = 0.0
    for c in song:
        a = int(c.beat * spb)
        v = chroma(x[:, a : a + int(c.dur * spb)])
        top = np.argsort(v)[::-1]
        root += c.root in top[:4]
        share += sum(int(p) in c.pcs for p in top[:3]) / 3
    return f"root in top4 {root / len(song):.0%}, chord tones in top3 {share / len(song):.0%}"


def main() -> None:
    plots = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    aud: dict[str, F] = {}
    print("music         sec   bars  LUFS  LRA  TP    DC      20-80 80-250 -800  -2k   -5k   -16k")
    for nm in (*LOOPS, "victory", "defeat"):
        p = OUT / "music" / f"{nm}.ogg"
        x = aud[nm] = read_audio(p)
        i, lra, tp = ebur(p)
        dc = float(np.abs(x.mean(axis=1)).max())
        print(f"{nm:11s} {x.shape[1] / SR:6.2f} {i:7.1f} {lra:4.1f} {tp:5.1f} {dc:.1e}  {bands(x)}")
        need(abs(i + 16) < 1.1, f"{nm} LUFS {i}")
        need(tp < -0.3, f"{nm} true peak {tp}")
        need(dc < 1e-3, f"{nm} DC {dc}")
        if nm in LOOPS:
            spb, bars_n = music.GRID[nm]
            need(x.shape[1] == spb * 4 * bars_n, f"{nm} length {x.shape[1]}")
            j1, j2 = seam(x)
            ph, con = beat_phase(flux(x), spb)
            print(f"            {60 * SR / spb:.1f} BPM {bars_n} bars; seam jump pct {j1:.0f}, curvature pct {j2:.0f}; grid offset {ph:.1f} ms, contrast {con:.2f}; {harmony(nm, x, spb)}")
            need(j1 < 99.5 and j2 < 99.9, f"{nm} seam {j1} {j2}")
            need(abs(ph) < 12, f"{nm} grid offset {ph}")
        else:
            need(6 <= x.shape[1] / SR <= 10, f"{nm} duration")
            need(np.abs(x[:, -50:]).max() < 0.003, f"{nm} tail")
    a, b = aud["run_splash"], aud["run_tight"]
    need(a.shape == b.shape, "run pair length")
    fa, fb = flux(a), flux(b)
    lag = np.arange(-30, 31)
    cc = np.array([np.corrcoef(fa[40:-40], np.roll(fb, k)[40:-40])[0, 1] for k in lag])
    print(f"run pair: same length {a.shape[1] == b.shape[1]}, onset cross-correlation peak at {lag[cc.argmax()] * 256 / SR * 1000:.1f} ms (r={cc.max():.2f}); equal-power midpoint {lufs((a + b) * 0.7071):.1f} LUFS")
    need(abs(int(lag[cc.argmax()])) <= 1, "run pair lag")

    print("\nsfx              ms    peak  start  end    DC      LUFS-ish  2-5k%  centroid")
    for nm in SFX:
        p = OUT / "sfx" / f"{nm}.wav"
        if not p.exists():
            bad.append(f"missing {nm}")
            continue
        with wave.open(str(p)) as w:
            need((w.getnchannels(), w.getframerate(), w.getsampwidth()) == (1, SR, 2), f"{nm} format")
            x = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768.0
        aud[nm] = x[None]
        s = np.abs(np.fft.rfft(x)) ** 2
        f = np.fft.rfftfreq(len(x), 1 / SR)
        hv = s[(f > 2000) & (f < 5000)].sum() / s.sum()
        pk = 20 * np.log10(np.abs(x).max())
        padded = np.pad(x, (SR // 2, SR // 2))[None]
        print(f"{nm:14s} {len(x) / SR * 1000:6.0f} {pk:6.2f} {abs(x[0]):.4f} {abs(x[-1]):.4f} {x.mean():8.1e} {lufs(padded):7.1f} {hv * 100:7.1f} {(f * s).sum() / s.sum():8.0f}")
        need(abs(pk + 3) < 0.15, f"{nm} peak {pk:.2f}")
        need(abs(x.mean()) < 2e-3, f"{nm} DC")
        if nm != "erase":
            need(abs(x[0]) < 0.02 and abs(x[-1]) < 0.004, f"{nm} edge {x[0]:.3f} {x[-1]:.3f}")
        else:
            j1, j2 = seam(np.tile(x, 3)[None])
            need(len(x) == SR and j1 < 99.5 and j2 < 99.5, f"erase loop {j1} {j2}")
    if plots:
        plot(plots, aud)
    print("\nFAIL " + "; ".join(bad) if bad else "\nall contract checks pass")
    sys.exit(bool(bad))


def plot(d: Path, aud: dict[str, F]) -> None:
    import matplotlib.pyplot as plt

    d.mkdir(parents=True, exist_ok=True)
    for nm in (*LOOPS, "victory", "defeat"):
        x = aud[nm].mean(axis=0)
        fig, ax = plt.subplots(3, 1, figsize=(24, 13), gridspec_kw={"height_ratios": [1, 3, 3]})
        spb, _ = music.GRID[nm]
        t = np.arange(len(x)) / (spb * 4)
        ax[0].plot(t[::20], x[::20], lw=0.3)
        ax[0].set_xlim(0, t[-1])
        ax[0].set_title(nm)
        for a, top, nfft in ((ax[1], 14000, 2048), (ax[2], 1300, 8192)):
            a.specgram(x + 1e-9, NFFT=nfft, noverlap=nfft // 2, Fs=SR, vmin=-125, vmax=-35, cmap="magma")
            a.set_ylim(40 if top < 2000 else 0, top)
            if top < 2000:
                a.set_yscale("log")
            a.set_xticks([b * spb * 4 / SR for b in range(0, int(t[-1]) + 1, 4)], [str(b + 1) for b in range(0, int(t[-1]) + 1, 4)])
        plt.tight_layout()
        plt.savefig(d / f"{nm}.png", dpi=60)
        plt.close(fig)
    have = [n for n in SFX if n in aud]
    fig, axs = plt.subplots(10, 8, figsize=(32, 30))
    for i, nm in enumerate(have):
        x = aud[nm][0]
        r, c = divmod(i, 8)
        t = np.arange(len(x)) / SR * 1000
        axs[r * 2, c].plot(t, x, lw=0.4)
        axs[r * 2, c].set_title(nm)
        axs[r * 2, c].set_xlim(0, t[-1])
        axs[r * 2, c].set_ylim(-0.75, 0.75)
        axs[r * 2 + 1, c].specgram(np.pad(x, (0, 600)) + 1e-8, NFFT=512, noverlap=448, Fs=SR, vmin=-130, vmax=-40, cmap="magma")
        axs[r * 2 + 1, c].set_ylim(0, 12000)
    plt.tight_layout()
    plt.savefig(d / "sfx.png", dpi=55)
    plt.close(fig)


if __name__ == "__main__":
    main()
