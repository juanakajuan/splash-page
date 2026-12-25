"""blender -b -P portraits.py -- name ... [ss=2]: 2048 px transparent hero and villain portraits from the sprite models."""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
from contract import *
import geo, ink, render
from rig import Pose, View
from cast import CHARS

def yaw(a):
    a = math.radians(a); M = np.eye(4); M[:3, 0] = (-math.cos(a), -math.sin(a), 0); M[:3, 1] = (math.sin(a), -math.cos(a), 0); return M

def look(target, dist, elev, roll=0.0):
    e = math.radians(elev); up = np.array([0, math.sin(e), math.cos(e)]); bk = np.array([0, -math.cos(e), math.sin(e)]); x = np.array([1.0, 0, 0]); c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    M = np.eye(4); M[:3, 0] = c * x + s * up; M[:3, 1] = c * up - s * x; M[:3, 2] = bk; M[:3, 3] = np.asarray(target, float) + bk * dist; return M

# yaw, camera target height/offset (x, z), distance, field of view, elevation, roll, light, pose
SHOTS = {
    "halftone": dict(yaw=26, at=(.02, 1.66), dist=3.05, fov=36, elev=-7, roll=4, pose=Pose(t=.12, wind=.34, lean=-2, chest_yaw=-8, head=(-6, 4, -4),
                     arm={1: dict(to=(.36, .04, .06), pole=(1, -.5, .1), local=True), -1: dict(to=(-.50, .40, .74), pole=(-.8, .1, -1), local=True)}, foot={1: (.1, 0, 0), -1: (-.1, 0, 0)})),
    "ampere": dict(yaw=24, at=(-.06, 1.68), dist=3.3, fov=34, elev=-6, roll=-6, pose=Pose(t=.25, wind=.3, lean=4, chest_yaw=10, head=(-8, 2, 6),
                     arm={1: dict(to=(.34, .30, .24), pole=(1, -.6, -.4), local=True), -1: dict(to=(-.42, .22, .84), pole=(-1, -.1, -.6), local=True)}, foot={1: (.1, 0, 0), -1: (-.1, 0, 0)})),
    "moth": dict(yaw=22, at=(.02, 1.60), dist=3.3, fov=37, elev=-5, roll=3, pose=Pose(t=.05, wind=.10, lean=8, chest_yaw=-6, head=(-8, -2, -4),
                     arm={1: dict(to=(.52, .10, .30), pole=(.6, -1, -.5), local=True), -1: dict(to=(-.42, .34, .46), pole=(-1, -.2, -.8), local=True)}, foot={1: (.1, 0, 0), -1: (-.1, 0, 0)})),
    "granite": dict(yaw=24, at=(.10, .84), dist=2.75, fov=36, elev=-4, roll=-3, pose=Pose(t=.1, wind=.1, lean=8, chest_yaw=8, head=(-6, 4, 5),
                     arm={1: dict(to=(.36, .30, .05), pole=(1, -.5, .2), local=True), -1: dict(to=(-.50, .20, .50), pole=(-1, -.1, -.6), local=True)}, foot={1: (.06, 0, 0), -1: (-.06, 0, 0)})),
    "speedline": dict(yaw=26, at=(-.02, 1.56), dist=3.02, fov=35, elev=-6, roll=-4, pose=Pose(t=.18, wind=.90, lean=8, chest_yaw=14, head=(-12, 4, 4),
                     arm={1: dict(to=(.38, -.10, .24), pole=(1, -.8, -.2), local=True), -1: dict(to=(-.36, .46, .52), pole=(-1, -.2, -.7), local=True)}, foot={1: (.12, 0, 0), -1: (-.12, 0, 0)})),
    "primate": dict(yaw=24, at=(.0, 3.02), dist=7.1, fov=42, elev=-9, roll=4, pose=Pose(t=.1, wind=.2, lean=10, chest_yaw=-6, head=(-8, 12, -6),
                     arm={1: dict(to=(.82, .52, .55), pole=(1, -.4, -.2), local=True), -1: dict(to=(-.72, .42, 1.30), pole=(-1, -.1, -.8), local=True)}, foot={1: (.1, 0, 0), -1: (-.1, 0, 0)})),
    "tyrant": dict(yaw=24, at=(.0, 3.35), dist=7.0, fov=42, elev=-9, roll=-3, pose=Pose(t=.1, wind=.12, lean=4, chest_yaw=8, head=(-8, 0, 3),
                     arm={1: dict(to=(.72, .36, .34), pole=(1, -.5, -.1), local=True), -1: dict(to=(-.66, .55, .95), pole=(-1, -.2, -.8), local=True)}, foot={1: (.1, 0, 0), -1: (-.1, 0, 0)})),
    "editor": dict(yaw=24, at=(.10, 4.28), dist=5.9, fov=38, elev=-8, roll=4, pose=Pose(t=.2, wind=.3, lean=14, chest_yaw=-4, head=(-4, -9, -7), pencil=np.array([-.10, .20, .98]),
                     arm={-1: dict(to=(-.50, .40, .40), pole=(-1, -.3, -.3), local=True), 1: dict(to=(.50, .40, .34), pole=(1, -.4, .1), local=True)}, foot={1: (.1, 0, 0), -1: (-.1, 0, 0)})),
}

def shot(stage, parts, W, H, SS, cam, fov, px, dots=(16.0, .30), light=(-.62, .52, .58), w_out=13.0, w_in=8.2, w_thin=5.2, w_paint=7.6, jump=.05, spot=0.0):
    """px is metres per output pixel at the subject."""
    stage.camera(cam, fov=fov, light=light); ps = stage.render(parts, W * SS, H * SS)
    pm = ink.cel(ps, parts, lw_units=w_paint * px, w_out=w_out, w_in=w_in, w_thin=w_thin, S=SS, res=2, jump=jump, dot=dots, spot=spot)
    return ink.down(pm, SS)

if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; SS = int(next((x[3:] for x in a if x.startswith("ss=")), 2)); t0 = time.time()
    stage = render.Stage(f"{WORK}/tmp/p{os.getpid()}", threads=4)
    for n in [x for x in a if "=" not in x]:
        s = SHOTS[n]; parts = CHARS[n]("idle" if n not in ("primate", "tyrant", "editor") else "walk", s["pose"].t, View(48) if n in HEROES else "front", hi=True, pose=s["pose"])
        W = yaw(s["yaw"]); [p.xf(W) for p in parts]; px = 2 * s["dist"] * math.tan(math.radians(s["fov"]) / 2) / PORTRAIT_PX
        im = shot(stage, parts, PORTRAIT_PX, PORTRAIT_PX, SS, look((s["at"][0], 0, s["at"][1]), s["dist"], s["elev"], s["roll"]), math.radians(s["fov"]), px, jump=.05 * (1.6 if n in ("primate", "tyrant", "editor") else 1))
        Image.fromarray(ink.straight(im), "RGBA").save(f"{PORTRAITS}/{n}.png", optimize=True); print(f"PORTRAIT {n} {time.time() - t0:.1f}s", flush=True)
