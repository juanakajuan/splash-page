"""blender -b -P build.py -- name [name:row ...] : renders atlas cells into the work folder, then packs the atlas."""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
from contract import *
import geo, ink, render
from cast import CHARS, STYLE

PITCH = 35.0; YAW = {"front": 48.0, "back": 132.0}; SS = 4; STICKER_W = 3 * RES

def world(view):
    a = math.radians(YAW[view]); M = np.eye(4)
    M[:3, 0] = (-math.cos(a), -math.sin(a), 0); M[:3, 1] = (math.sin(a), -math.cos(a), 0); return M

def sprite_camera(cell):
    p = math.radians(PITCH); up = np.array([0, math.sin(p), math.cos(p)]); bk = np.array([0, -math.cos(p), math.sin(p)])
    M = np.eye(4); M[:3, 1] = up; M[:3, 2] = bk; M[:3, 3] = up * (cell / 2 - GROUND) / PPM + bk * 30; return M

_push = {}
def push(name):
    """Constant step away from the camera so the frontmost boot and its outline stay inside the cell."""
    if name not in _push:
        cell, rows = ATLAS[name]; st = STYLE.get(name, {}); lo = 0.0; s = math.sin(math.radians(PITCH)); c = math.cos(math.radians(PITCH))
        for row in rows:
            clip, view = row.rsplit("_", 1); W = world(view)
            for f in range(COLS):
                for p in CHARS[name](clip, f / COLS, view):
                    V = p.xf(W).V; lo = min(lo, (V[:, 1] * s + V[:, 2] * c).min())
        room = (GROUND - 3 - st.get("w_out", 2.6) * RES * 1.17 - (STICKER_W if name in STICKER else 0)) / PPM
        _push[name] = max(0.0, -lo - room) / s
        print(f"PUSH {name} {_push[name] * s * PPM:.1f}px", flush=True)
    return _push[name]

def cell_image(stage, name, row, f, cell):
    clip, view = row.rsplit("_", 1); st = STYLE.get(name, {})
    parts = CHARS[name](clip, f / COLS, view)
    W = world(view); W = geo.T(0, push(name), 0) @ W
    for p in parts: p.xf(W)
    stage.camera(sprite_camera(cell), ortho=cell / PPM)
    ps = stage.render(parts, cell * SS, cell * SS)
    pm = ink.cel(ps, parts, lw_units=st.get("w_paint", 1.3) * RES / PPM, w_out=st.get("w_out", 2.6) * RES, w_in=st.get("w_in", 1.45) * RES, w_thin=st.get("w_thin", .95) * RES,
                 sticker=STICKER_W if name in STICKER else 0.0, S=SS, res=RES, jump=st.get("jump", 0.07), **st.get("cel", {}))
    return ink.down(pm, SS)

def pack(name):
    cell, rows = ATLAS[name]; at = np.zeros((cell * len(rows), cell * COLS, 4), np.float32)
    for r in range(len(rows)):
        for f in range(COLS):
            p = f"{WORK}/cells/{name}_{r}_{f}.npy"
            if os.path.exists(p): at[r * cell:(r + 1) * cell, f * cell:(f + 1) * cell] = np.load(p)
    return at

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]; os.makedirs(f"{WORK}/cells", exist_ok=True); t0 = time.time()
    frames = [int(a[2:]) for a in args if a.startswith("f=")] or range(COLS)
    names = [a for a in args if "=" not in a]
    stage = render.Stage(f"{WORK}/tmp/{os.getpid()}", threads=2)
    for a in names:
        name, _, only = a.partition(":"); cell, rows = ATLAS[name]
        for r, row in enumerate(rows):
            if only and str(r) not in only: continue
            for f in frames: np.save(f"{WORK}/cells/{name}_{r}_{f}.npy", cell_image(stage, name, row, f, cell).astype(np.float32))
        if "draft=1" not in args: Image.fromarray(ink.straight(pack(name)), "RGBA").save(f"{SPRITES}/{name}.png", optimize=True)
        print(f"BUILT {name} {time.time() - t0:.1f}s", flush=True)
