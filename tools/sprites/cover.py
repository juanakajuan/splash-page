"""blender -b -P cover.py -- [ss=2]: 3840x2160 title key art, composited from separately lit character shots."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from contract import *
import geo, ink, render
from ink import hexc
from rig import Pose, View
from cast import CHARS
from portraits import look

W, H = 1920, 1080                                         # layout units; K output pixels to each
K = 2
SS = int(next((x[3:] for x in sys.argv if x.startswith("ss=")), 2))
CX, CY = 1290, 560                                        # sunburst centre

def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def background():
    k = 2; yy, xx = np.mgrid[0:H * K * k, 0:W * K * k] / (K * k); dx, dy = xx - CX, yy - CY; r = np.hypot(dx, dy); a = np.arctan2(dy, dx)
    ray = (np.floor(a / (2 * math.pi) * 36 + .25) % 2) == 0
    im = np.where(ray[..., None], hexc("ffd12e"), hexc("ffb31f"))
    # the burst burns out into orange, magenta and night purple through growing Ben-Day dots
    warm = smooth(330, 760, r + 60 * np.sin(a * 5)); im[ink.dots(xx, yy, 17, .86 * warm)] = hexc("f0632a")
    left = smooth(1010, 640, xx + .18 * (yy - 540)); im[ink.dots(xx, yy, 17, .86 * left)] = hexc("b02a6e")
    night = smooth(860, 470, xx + .18 * (yy - 540)); base = np.where(ray[..., None], hexc("3a2470"), hexc("341f66"))
    m = ink.dots(xx, yy, 17, .86 * night); im[m] = base[m]
    top = smooth(330, -120, yy) * smooth(900, 1200, xx); m = ink.dots(xx, yy, 17, .60 * top); im[m] = hexc("e8317a")
    return im.reshape(H * K, k, W * K, k, 3).mean((1, 3))

def skyline(seed, base, hmin, hmax, wmin, wmax, col, lit, edge, taper=0.0, win=.35):
    """Deco towers as flat shapes with lit windows; returns premultiplied RGBA."""
    k = 2 * K; g = np.random.default_rng(seed); im = Image.new("RGBA", (W * k, H * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = -40
    while x < W + 40:
        w = int(g.uniform(wmin, wmax)); h = g.uniform(hmin, hmax) * (1 - taper * math.exp(-((x - 300) / 420) ** 2)); y = base - h
        R = lambda x0, y0, x1, y1, c, o=edge, wd=3: d.rectangle([x0 * k, y0 * k, x1 * k, y1 * k], fill=c, outline=o, width=wd * k)
        style = g.integers(0, 4)
        if style == 1: R(x + w * .2, y - h * .12, x + w * .8, y + 4, col); R(x + w * .38, y - h * .24, x + w * .62, y - h * .12 + 3, col); d.line([(x + w * .5) * k, (y - h * .24) * k, (x + w * .5) * k, (y - h * .45) * k], fill=edge, width=4 * k)
        if style == 2: d.polygon([((x + w * .1) * k, y * k), ((x + w * .5) * k, (y - w * .5) * k), ((x + w * .9) * k, y * k)], fill=col, outline=edge, width=3 * k)
        if style == 3: R(x + w * .55, y - 26, x + w * .85, y - 6, col); d.polygon([((x + w * .52) * k, (y - 24) * k), ((x + w * .70) * k, (y - 42) * k), ((x + w * .88) * k, (y - 24) * k)], fill=col, outline=edge, width=3 * k); [d.line([(x + w * q) * k, (y - 6) * k, (x + w * q) * k, y * k], fill=edge, width=3 * k) for q in (.6, .8)]
        R(x, y, x + w, H + 20, col); n = max(2, int(w / 21)); cw = (w - 14) / n
        for i in range(n):
            for j in range(int((H - y) / 24)):
                if g.random() < win: d.rectangle([(x + 9 + i * cw) * k, (y + 14 + j * 24) * k, (x + 5 + (i + .72) * cw) * k, (y + 26 + j * 24) * k], fill=lit)
        x += w + int(g.uniform(-4, 10))
    a = np.asarray(im, float) / 255; a[..., :3] *= a[..., 3:]; return a.reshape(H * K, 2, W * K, 2, 4).mean((1, 3))

def over(bg, fg, x=0, y=0):
    h, w = fg.shape[:2]; x, y = x * K, y * K; x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W * K), min(y + h, H * K); f = fg[y0 - y:y1 - y, x0 - x:x1 - x]
    bg[y0:y1, x0:x1] = bg[y0:y1, x0:x1] * (1 - f[..., 3:]) + f[..., :3]; return bg

# canvas (w, h) and paste (x, y) in layout units; at = subject point centred in the canvas
LAYERS = {
    "editor": dict(size=(1300, 1080), pos=(690, -86), yaw=14, at=(.0, 3.75), dist=5.6, fov=50, elev=-9, roll=0, light=(-.30, -.10, .86), sticker=0, w=(8, 5, 3.4, 5),
                   pose=Pose(t=.2, wind=.3, lean=16, chest_yaw=0, head=(0, -17, -5), grip=2.25, pencil=np.array([.16, .10, .98]), arm={-1: dict(to=(-.74, .40, .74), pole=(-1, -.3, -.5), local=True), 1: dict(to=(.80, .50, .72), pole=(1, -.3, -.3), local=True)}, foot={1: (.1, 0, 0), -1: (-.1, 0, 0)})),
    "moth": dict(size=(640, 640), pos=(1400, 190), yaw=-8, at=(.0, 2.02), dist=4.6, fov=46, elev=-6, roll=-14, light=(-.55, .55, .62), sticker=6, w=(6, 3.8, 2.6, 3.8),
                 pose=Pose(t=.05, root=(0, 0, .5), wind=.10, wing=.35, lean=18, chest_yaw=0, head=(0, 6, 0), arm={1: dict(to=(.52, .16, .52), pole=(.6, -1, -.5), local=True), -1: dict(to=(-.52, .16, .52), pole=(-.6, -1, -.5), local=True)}, foot={1: (-.35, .62, -50), -1: (.10, .95, -30)})),
    "ampere": dict(size=(620, 680), pos=(640, 130), yaw=26, at=(.05, 1.95), dist=4.6, fov=46, elev=-8, roll=14, light=(-.40, .55, .70), sticker=6, w=(6, 3.8, 2.6, 3.8),
                   pose=Pose(t=.25, root=(0, 0, .5), wind=.4, lean=20, chest_yaw=8, head=(0, 6, 4), arm={-1: dict(to=(-.36, .46, .74), pole=(-1, -.3, -.6), local=True), 1: dict(to=(.44, .02, .06), pole=(1, -.8, 0), local=True)}, foot={1: (-.42, .72, -55), -1: (.22, .95, -30)})),
    "granite": dict(size=(640, 580), pos=(1375, 690), yaw=0, at=(.0, 1.12), dist=3.0, fov=46, elev=-4, roll=-10, light=(-.55, .55, .62), sticker=6, w=(6, 3.8, 2.6, 3.8),
                    pose=Pose(t=.1, root=(0, 0, .35), wind=.1, lean=16, chest_yaw=-6, head=(4, 0, 4), arm={1: dict(to=(.30, .42, .42), pole=(1, -.5, -.2), local=True), -1: dict(to=(-.52, .16, .52), pole=(-1, -.1, -.6), local=True)}, foot={1: (-.06, .40, -30), -1: (.10, .42, -20)})),
    "halftone": dict(size=(1100, 1100), pos=(735, 188), yaw=8, at=(.02, 2.34), dist=2.9, fov=66, elev=-13, roll=9, light=(-.50, .58, .62), sticker=9, w=(9, 6, 4, 5.5),
                     pose=Pose(t=.12, root=(0, 0, 1.0), lean=26, chest_yaw=16, chest_roll=-6, head=(4, 14, -4), arm={1: dict(to=(.62, .62, .56), pole=(1, .1, -.9), local=True), -1: dict(to=(-.62, -.16, .30), pole=(-.7, -1, .2), local=True)},
                               foot={1: (-.62, 1.05, -65, .05), -1: (.34, 1.36, -28, .02)}, cape=dict(L=1.75, w0=.31, w1=1.5, wind=.50, drop=-.80, top=.80, back=.21, amp=.10, folds=2.5, curl=0, nu=97, nv=49))),
}

def layer(stage, n):
    s = LAYERS[n]; P = s["pose"]; w, h = s["size"]; parts = CHARS[n]("walk" if n == "editor" else "idle", P.t, View(48) if n in HEROES else "front", hi=True, pose=P); M = geo.R("z", s["yaw"] + 180); [p.xf(M) for p in parts]
    px = 2 * s["dist"] * math.tan(math.radians(s["fov"]) / 2) / w; a, b, c, d = s["w"]; a, b, c = a * K, b * K * .92, c * K * .9
    stage.camera(look((s["at"][0], 0, s["at"][1]), s["dist"], s["elev"], s["roll"]), fov=math.radians(s["fov"]), light=s["light"]); ps = stage.render(parts, w * K * SS, h * K * SS)
    return ink.down(ink.cel(ps, parts, lw_units=d * px, w_out=a, w_in=b, w_thin=c, sticker=s["sticker"] * K, S=SS, res=K, jump=.05 if n != "editor" else .09, dot=(16.0, .30)), SS)

if __name__ == "__main__":
    only = [x[5:].split(",") for x in sys.argv if x.startswith("only=")]; stage = render.Stage(f"{WORK}/tmp/cover", threads=6); os.makedirs(f"{WORK}/cover", exist_ok=True)
    for n in LAYERS:
        p = f"{WORK}/cover/{n}.npy"
        if not only or n in only[0] or not os.path.exists(p): np.save(p, layer(stage, n).astype(np.float32)); print("LAYER", n, flush=True)
    L = {n: np.load(f"{WORK}/cover/{n}.npy").astype(float) for n in LAYERS}
    im = background(); E = L["editor"]
    # the villain sits back in the picture: pushed towards night purple, with a hot rim where the burst wraps him
    e = E.copy(); a = E[..., 3:]; tint = np.where(((E[..., 0] > .8) & (E[..., 1] > .45) & (E[..., 2] < .4))[..., None], 1.0, np.array([.84, .72, 1.0])); e[..., :3] = E[..., :3] * tint + a * hexc("2a1650") * .06
    glow = np.clip(nd.binary_dilation(E[..., 3] > .5, iterations=8 * K).astype(float) - E[..., 3], 0, 1); glow = nd.gaussian_filter(glow, .8)
    im = over(im, np.dstack([glow[..., None] * hexc("fff6b8"), glow]), *LAYERS["editor"]["pos"]); im = over(im, e, *LAYERS["editor"]["pos"])
    im = over(im, skyline(3, H + 30, 190, 380, 70, 130, "#6b3fa0", "#b98be0", "#2a1650", .55, .22)); im = over(im, skyline(8, H + 40, 110, 250, 90, 170, "#2b1a5c", "#ffd12e", "#14121f", .45, .30))
    for n in ("moth", "granite", "halftone", "ampere"): im = over(im, L[n], *LAYERS[n]["pos"])
    Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8), "RGB").save(f"{PORTRAITS}/cover.png", optimize=True); print("COVER", flush=True)
