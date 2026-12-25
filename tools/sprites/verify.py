"""Checks every atlas and portrait against the contract. Exit code 1 on any failure."""
import sys
import numpy as np
from PIL import Image
from contract import *
bad = 0
def check(ok, msg):
    global bad
    if not ok: bad += 1; print("  FAIL", msg)
for n, (c, rows) in ATLAS.items():
    im = Image.open(f"{SPRITES}/{n}.png"); check(im.mode == "RGBA" and im.size == atlas_size(n), f"{n} size {im.size} {im.mode}")
    A = np.asarray(im).astype(np.float32); a = A[..., 3]; foot = []; loop = []
    for r in range(len(rows)):
        cells = [A[y:y + c, x:x + c] for x, y in (corner(n, r, f) for f in range(COLS))]; al = [x[..., 3] / 255 for x in cells]
        for f, m in enumerate(al):
            check(m.sum() > c * c * .02, f"{n} r{r} f{f} nearly empty"); e = max(m[0].max(), m[-1].max(), m[:, 0].max(), m[:, -1].max()); check(e < .1, f"{n} r{r} f{f} touches the cell edge")
        low = [np.nonzero(m.max(1) > .5)[0].max() for m in al]; foot.append(max(low) - (c - GROUND))
        # loop: the wrap 7->0 must be no bigger than the largest ordinary step
        if rows[r].startswith("dash"): continue                      # plays once
        d = [np.abs(al[f] - al[(f + 1) % COLS]).mean() for f in range(COLS)]; loop.append(d[-1] / max(d[:-1])); check(d[-1] <= 1.3 * max(d[:-1]), f"{n} r{r} loop jump {loop[-1]:.2f}"); check(min(d) > 1e-4, f"{n} r{r} has a frozen step")
    # clean edges: partly transparent pixels carry the ink or sticker colour, transparent neighbours carry the same bled colour
    part = (a > 8) & (a < 200); lum = A[..., :3].mean(-1)[part]; ok = (lum > 235) if n in STICKER else (lum < 120); check(ok.mean() > .97, f"{n} fringe {1 - ok.mean():.3f}")
    ring = np.zeros_like(part); ring[1:] |= part[:-1]; ring[:-1] |= part[1:]; ring[:, 1:] |= part[:, :-1]; ring[:, :-1] |= part[:, 1:]; ring &= a == 0; lr = A[..., :3].mean(-1)[ring]; check((((lr > 235) if n in STICKER else (lr < 130)).mean()) > .97, f"{n} bleed")
    soft = len(np.unique(A[..., 3])); check(soft > 12, f"{n} aliased")
    print(f"{n:10s} {im.size} lowest px below contact {foot}  loop ratio {[round(x, 2) for x in loop]}")
for n in PORTRAIT_NAMES:
    im = Image.open(f"{PORTRAITS}/{n}.png"); a = np.asarray(im)[..., 3]; check(im.size == (PORTRAIT_PX, PORTRAIT_PX) and im.mode == "RGBA" and a[:5, :5].max() == 0 and a.max() == 255, f"portrait {n}")
im = Image.open(f"{PORTRAITS}/cover.png"); check(im.size == COVER_PX and im.mode == "RGB", "cover"); print("FAILURES", bad); sys.exit(bad > 0)
