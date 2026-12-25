"""blender -b -P build.py -- name [name:first-last ...] : renders atlas cells into the work folder, then packs the atlas.
A range of strips is only rendered, so several workers can share one character; pack=1 packs without rendering (and runs under plain python3)."""
from concurrent.futures import ThreadPoolExecutor
import sys, os, math, time, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
from contract import *
import geo, ink
from cast import CHARS, STYLE
from rig import View

PITCH = 35.0; YAW = {"front": 48.0, "back": 132.0}; SS = 4; STICKER_W = 3 * RES

def view_of(row):
    """Clip name, what the character function is told, and the turn in degrees."""
    clip, view = row.rsplit("_", 1)
    return (clip, View(int(view)), int(view)) if view.isdigit() else (clip, view, YAW[view])

def world(yaw):
    a = math.radians(yaw); M = np.eye(4)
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
            clip, view, yaw = view_of(row); W = world(yaw)
            for f in range(COLS):
                for p in CHARS[name](clip, f / COLS, view):
                    V = p.xf(W).V; lo = min(lo, (V[:, 1] * s + V[:, 2] * c).min())
        room = (GROUND - 3 - st.get("w_out", 2.6) * RES * 1.17 - (STICKER_W if name in STICKER else 0)) / PPM
        _push[name] = max(0.0, -lo - room) / s
        print(f"PUSH {name} {_push[name] * s * PPM:.1f}px", flush=True)
    return _push[name]

def _finish_cell(ps, parts, st, w_out, sticker, box, cell, out_path):
    pm = ink.cel(ps, parts, lw_units=st.get("w_paint", 1.3) * RES / PPM, w_out=w_out, w_in=st.get("w_in", 1.45) * RES, w_thin=st.get("w_thin", .95) * RES,
                 sticker=sticker, S=SS, res=RES, jump=st.get("jump", 0.07), at=box[:2], **st.get("cel", {}))
    x0, y0, x1, y1 = (v // SS for v in box); out = np.zeros((cell, cell, 4)); out[y0:y1, x0:x1] = ink.down(pm, SS)
    np.save(out_path, out.astype(np.float16))
    return out

def render_cell(stage, name, row, f, cell, draft=False):
    clip, view, yaw = view_of(row); st = STYLE.get(name, {})
    parts = CHARS[name](clip, f / COLS, view)
    W = world(yaw); W = geo.T(0, 0 if draft else push(name), 0) @ W
    for p in parts: p.xf(W)
    stage.camera(sprite_camera(cell), ortho=cell / PPM)
    w_out = st.get("w_out", 2.6) * RES; sticker = STICKER_W if name in STICKER else 0.0
    # The character fills a fraction of its cell, so only its own box is rendered and inked. The margin holds the outline and every clean-up filter.
    box = stage.box(parts, cell * SS, cell * SS, margin=(w_out * 1.5 + sticker + 6 * RES) * SS, step=SS)
    ps = stage.render(parts, cell * SS, cell * SS, box)
    return ps, parts, st, w_out, sticker, box

def cell_image(stage, name, row, f, cell):
    ps, parts, st, w_out, sticker, box = render_cell(stage, name, row, f, cell, draft="draft=1" in sys.argv)
    pm = ink.cel(ps, parts, lw_units=st.get("w_paint", 1.3) * RES / PPM, w_out=w_out, w_in=st.get("w_in", 1.45) * RES, w_thin=st.get("w_thin", .95) * RES,
                 sticker=sticker, S=SS, res=RES, jump=st.get("jump", 0.07), at=box[:2], **st.get("cel", {}))
    x0, y0, x1, y1 = (v // SS for v in box); out = np.zeros((cell, cell, 4)); out[y0:y1, x0:x1] = ink.down(pm, SS); return out

def _load_straight(args):
    name, r, f = args
    return r, f, ink.straight(np.load(f"{WORK}/cells/{name}_{r}_{f}.npy"))

def pack(name):
    cell, rows = ATLAS[name]; w, h = atlas_size(name); at = np.zeros((h, w, 4), np.uint8)
    jobs = [(name, r, f) for r in range(len(rows)) for f in range(COLS)]
    workers = min(os.cpu_count() or 4, len(jobs))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for r, f, px in pool.map(_load_straight, jobs):
            x, y = corner(name, r, f)
            at[y:y + cell, x:x + cell] = px
    return at

def _render_threads(args):
    for a in args:
        if a.startswith("threads="):
            return max(1, int(a.split("=", 1)[1]))
    env = os.environ.get("SPLASH_THREADS")
    if env:
        return max(1, int(env))
    return max(2, os.cpu_count() or 4)

def _tmp_prefix():
    base = "/dev/shm" if os.path.isdir("/dev/shm") and os.access("/dev/shm", os.W_OK) else tempfile.gettempdir()
    return os.path.join(base, "splash-sprites-exr", str(os.getpid()))

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    os.makedirs(f"{WORK}/cells", exist_ok=True); t0 = time.time()
    frames = [int(a[2:]) for a in args if a.startswith("f=")] or range(COLS)
    names = [a for a in args if "=" not in a]
    only_pack = "pack=1" in args
    draft = "draft=1" in args
    stage = None
    if not only_pack:
        import render
        stage = render.Stage(_tmp_prefix(), threads=_render_threads(args))
    # Overlap NumPy/SciPy inking with the next Cycles render inside each worker.
    with ThreadPoolExecutor(max_workers=2) as ink_pool:
        for a in names:
            name, _, only = a.partition(":"); cell, rows = ATLAS[name]
            pending = []
            for r, row in enumerate(rows):
                if only_pack or only and not int(only.split("-")[0]) <= r <= int(only.split("-")[-1]): continue
                for f in frames:
                    ps, parts, st, w_out, sticker, box = render_cell(stage, name, row, f, cell, draft=draft)
                    pending.append(ink_pool.submit(_finish_cell, ps, parts, st, w_out, sticker, box, cell, f"{WORK}/cells/{name}_{r}_{f}.npy"))
                    # Cap in-flight numpy arrays to bound peak worker RAM.
                    if len(pending) >= 2:
                        pending.pop(0).result()
            for fut in pending:
                fut.result()
            if not only and not draft:
                Image.fromarray(pack(name), "RGBA").save(f"{SPRITES}/{name}.png", optimize=True)
            print(f"BUILT {name} {time.time() - t0:.1f}s", flush=True)
