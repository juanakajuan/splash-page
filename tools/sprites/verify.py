"""Checks every atlas and portrait against the contract. Exit code 1 on any failure."""
from concurrent.futures import ThreadPoolExecutor
import os
import sys
import numpy as np
from PIL import Image
from contract import *


def check_atlas(item):
    n, (c, rows) = item
    fails = []

    def check(ok, msg):
        if not ok:
            fails.append(f"  FAIL {msg}")

    im = Image.open(f"{SPRITES}/{n}.png")
    check(im.mode == "RGBA" and im.size == atlas_size(n), f"{n} size {im.size} {im.mode}")
    A = np.asarray(im)
    a = A[..., 3]
    foot = []
    loop = []
    min_sum = c * c * 0.02 * 255.0
    for r in range(len(rows)):
        x0, y0 = corner(n, r, 0)
        # Shape: (COLS, c, c) contiguous per frame via transpose
        strip = a[y0 : y0 + c, x0 : x0 + c * COLS].reshape(c, COLS, c)
        al = [strip[:, f, :] for f in range(COLS)]
        for f, m in enumerate(al):
            check(int(m.sum()) > min_sum, f"{n} r{r} f{f} nearly empty")
            e = max(int(m[0].max()), int(m[-1].max()), int(m[:, 0].max()), int(m[:, -1].max())) / 255.0
            check(e < 0.1, f"{n} r{r} f{f} touches the cell edge")
        low = [int(np.nonzero(m.max(1) > 127)[0].max()) for m in al]
        foot.append(max(low) - (c - GROUND))
        # loop: the wrap 7->0 must be no bigger than the largest ordinary step
        if rows[r].startswith("dash"):
            continue  # plays once
        s16 = strip.astype(np.int16)
        diffs = np.abs(s16 - np.roll(s16, -1, axis=1)).mean(axis=(0, 2)) / 255.0
        d = diffs.tolist()
        loop.append(d[-1] / max(d[:-1]))
        check(d[-1] <= 1.3 * max(d[:-1]), f"{n} r{r} loop jump {loop[-1]:.2f}")
        check(min(d) > 1e-4, f"{n} r{r} has a frozen step")
    # clean edges: partly transparent pixels carry the ink or sticker colour, transparent neighbours carry the same bled colour
    part = (a > 8) & (a < 200)
    lum = A[part, :3].mean(-1)
    ok = (lum > 235) if n in STICKER else (lum < 120)
    check(ok.mean() > 0.97, f"{n} fringe {1 - ok.mean():.3f}")
    ring = np.zeros_like(part)
    ring[1:] |= part[:-1]
    ring[:-1] |= part[1:]
    ring[:, 1:] |= part[:, :-1]
    ring[:, :-1] |= part[:, 1:]
    ring &= a == 0
    lr = A[ring, :3].mean(-1)
    check((((lr > 235) if n in STICKER else (lr < 130)).mean()) > 0.97, f"{n} bleed")
    soft = int(np.count_nonzero(np.bincount(a.ravel(), minlength=256)))
    check(soft > 12, f"{n} aliased")
    summary = f"{n:10s} {im.size} lowest px below contact {foot}  loop ratio {[round(x, 2) for x in loop]}"
    return fails, summary


def check_portrait(n):
    im = Image.open(f"{PORTRAITS}/{n}.png")
    a = np.asarray(im)[..., 3]
    ok = im.size == (PORTRAIT_PX, PORTRAIT_PX) and im.mode == "RGBA" and a[:5, :5].max() == 0 and a.max() == 255
    return [] if ok else [f"  FAIL portrait {n}"]


def check_cover():
    im = Image.open(f"{PORTRAITS}/cover.png")
    ok = im.size == COVER_PX and im.mode == "RGB"
    return [] if ok else ["  FAIL cover"]


def main():
    workers = min(os.cpu_count() or 4, len(ATLAS) + len(PORTRAIT_NAMES) + 1)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        atlas_futs = [pool.submit(check_atlas, item) for item in ATLAS.items()]
        portrait_futs = [pool.submit(check_portrait, n) for n in PORTRAIT_NAMES]
        cover_fut = pool.submit(check_cover)
        bad = 0
        for fut in atlas_futs:
            fails, summary = fut.result()
            for msg in fails:
                print(msg)
            bad += len(fails)
            print(summary)
        for fut in [*portrait_futs, cover_fut]:
            fails = fut.result()
            for msg in fails:
                print(msg)
            bad += len(fails)
    print("FAILURES", bad)
    sys.exit(bad > 0)


if __name__ == "__main__":
    main()
