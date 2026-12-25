"""Data passes -> flat cel colour, painted decals and ink lines."""
import math
import numpy as np
from scipy import ndimage as nd

def hexc(h):
    h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255

INK = hexc("14121f")
_S = np.array([0.62, 0.50, 0.70])
#        name: base | (base, shade) | (base, shade, light)
PALETTE = {
    "white": ("ffffff", "b9c6ea"), "paper": ("f4ead2", "c3b5b8"), "cream": ("fbeecb", "d3b498"),
    "red": ("e5322d", "a81c3e", "ff6a4d"), "deepred": ("a81c33", "6c1236"),
    "gold": ("ffc21f", "d9771c", "fff0a0"), "yellow": ("ffd12e", "e8912a", "fff6b8"),
    "amber": ("f7a524", "c9701f"), "cyan": ("19b5e0", "1c70b8", "8be6fa"), "sky": ("a5e6f8", "62acd8", "ffffff"), "blue": ("2f4fd0", "26298a", "6d92ff"),
    "magenta": ("e8317a", "9c1c66", "ff86b0"), "pink": ("ff9db0", "d45f88", "ffd0d8"),
    "skin": ("ffc79c", "dc8068", "ffe2c4"), "skin2": ("f2b083", "c06a5c", "ffd0a8"), "skin3": ("a9694a", "703a3e", "cf9068"),
    "blush": ("ff9c80", "cf6558"),
    "hairblack": ("2b2a55", "17152f", "4f7fd8"), "ink": ("211d33", "14121f", "4a4570"),
    "rust": ("b8502a", "7b2c30", "e07c40"), "brown": ("7d4a35", "4c2a34", "a8704a"), "tan": ("d9a566", "a86a50", "f3cf94"),
    "stone": ("a9adb8", "6c6c8a", "d9dde2"), "stonehair": ("dfe3ea", "9a9fbe", "ffffff"),
    "purple": ("6b3fa0", "402468", "9a6ad0"), "darkpurple": ("45286e", "291748", "6b46a0"), "lilac": ("d3b6f0", "9a78cc", "f2e6ff"),
    "green": ("9ccc3c", "5b8a34", "dcf77c"), "darkgreen": ("4f7a35", "2f4c34", "7fae48"), "lime": ("d4f26a", "9ccc3c"),
    "orange": ("f0802a", "b0432c", "ffb45c"), "darkorange": ("b8502a", "7b2c30"),
    "steel": ("a99cc4", "6d5f98", "e2daf0"), "darksteel": ("63587f", "3e3660", "8f84ae"),
    "brass": ("e0a23a", "9c5a34", "ffe08a"), "iron": ("3d3552", "241e38", "665c86"),
    "news": ("d8c8a4", "8f7a86", "f2e8c8"), "coat": ("f1eefc", "a79dd0", "ffffff"), "greyhair": ("8d86a6", "544c74", "d3cde6"), "teal": ("5fb7a8", "3a7d86", "a0e0cc"), "suit": ("2c2740", "17142a", "57507e"),
    "pale": ("e6e0d2", "a49cb0", "ffffff"), "eraser": ("ff8fa6", "cc5580", "ffc4d0"), "pencil": ("2f6fe0", "2341a0", "7fb4ff"),
    "wood": ("f3cf94", "c08a60", "fff0c8"), "stain": ("e5322d", "9c1740"),
    "sketch": ("fdfbf4", "dfe3ee"), "pblue": ("5b9be8", "5b9be8"), "pgrey": ("8d93a8", "8d93a8"),
    "fur": ("4b3a66", "2b2144", "7a64a0"), "furface": ("a592b8", "6f5a8a", "c9b8d8"),
    "glow": ("fff6b8", "fff6b8"), "flame": ("ff7a1f", "ff7a1f"), "flamein": ("ffe14a", "ffe14a"), "glass": ("b8f0c8", "6fb8a8", "ffffff"),
    "brain": ("ff9db0", "d45f88", "ffd0d8"), "spark": ("ffffff", "ffffff"), "red_glow": ("ff4a2e", "ff4a2e"),
}
IDX = {k: i for i, k in enumerate(PALETTE)}
_rows = []
for v in PALETTE.values():
    v = (v,) if isinstance(v, str) else v
    b = hexc(v[0]); s = hexc(v[1]) if len(v) > 1 else b * _S; l = hexc(v[2]) if len(v) > 2 else b
    _rows.append([s, b, l])
TONES = np.array(_rows)


# ---- 2D shapes in paint space. Every function returns a boolean mask or signed distance.
def ell(x, y, cx, cy, rx, ry=None, rot=0):
    ry = rx if ry is None else ry; a = math.radians(rot); c, s = math.cos(a), math.sin(a)
    u, v = x - cx, y - cy; u, v = c * u + s * v, -s * u + c * v
    q = np.sqrt((u / rx) ** 2 + (v / ry) ** 2)
    return (q - 1) * min(rx, ry)

def poly(x, y, pts):
    """Signed distance to a closed polygon (negative inside)."""
    P = np.asarray(pts, float); d = np.full(x.shape, 1e9); ins = np.zeros(x.shape, bool)
    for (ax, ay), (bx, by) in zip(P, np.roll(P, -1, 0)):
        ex, ey = bx - ax, by - ay; wx, wy = x - ax, y - ay
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey + 1e-12), 0, 1)
        d = np.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2)
        ins ^= ((ay > y) != (by > y)) & (x < ex * (y - ay) / (ey if abs(ey) > 1e-12 else 1e-12) + ax)
    return np.where(ins, -1, 1) * np.sqrt(d)

def curve(pts, n=24):
    from geo import spline_path
    P = np.array([(a, b, 0) for a, b in pts], float)
    return spline_path(P, n)[:, :2]

def stroke(x, y, pts, w, smooth=True, taper=(0.15, 0.15)):
    """Brush stroke of full width w along pts, tapering to the given fraction at each end."""
    P = curve(pts) if smooth and len(pts) > 2 else np.asarray(pts, float)
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; L = L / L[-1]
    best = np.full(x.shape, 1e9)
    for i in range(len(P) - 1):
        ax, ay = P[i]; ex, ey = P[i + 1] - P[i]; wx, wy = x - ax, y - ay
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey + 1e-12), 0, 1)
        d = np.hypot(wx - ex * t, wy - ey * t); s = L[i] + (L[i + 1] - L[i]) * t
        k = np.where(s < .5, taper[0] + (1 - taper[0]) * np.sin(np.minimum(s * 2, 1) * math.pi / 2), taper[1] + (1 - taper[1]) * np.sin(np.minimum((1 - s) * 2, 1) * math.pi / 2))
        best = np.minimum(best, d - w / 2 * k)
    return best < 0

def dots(x, y, pitch, frac):
    """Staggered Ben-Day dots; frac is the ink coverage radius 0..0.75 (array or scalar) in units of pitch."""
    c = math.sqrt(0.5); u, v = (x + y) * c / pitch, (x - y) * c / pitch
    return np.hypot(u - np.rint(u), v - np.rint(v)) < frac


class Paint:
    """Pixels of one material. Painters fill flat colour names and ink masks in rest coordinates."""
    def __init__(self, C, back, lw, name):
        self.x, self.y, self.z = C[:, 0], C[:, 1], C[:, 2]
        self.back, self.lw = back, lw
        self.col = np.zeros(len(C), int); self.line = np.zeros(len(C), bool)
        self.flat = np.zeros(len(C), bool); self.pale = np.zeros(len(C), bool)
        self.fill(np.ones(len(C), bool), name)

    def fill(self, m, name, flat=False):
        self.col[m] = IDX[name]; self.line[m] = False; self.flat[m] = flat

    def ink(self, m):
        self.line |= m

    def shape(self, d, name, w=1.0, flat=False):
        """Filled shape from a signed distance with an ink rim of w line widths."""
        self.fill(d < 0, name, flat)
        if w: self.ink(np.abs(d) < self.lw * w / 2)


MATS = {}
def mat(name, base="white", shade=0.0, vis=True, light=0.90):
    """Register a painter. shade is the N.L threshold of the shadow band; vis=False ignores cast shadows."""
    def deco(fn): MATS[name] = (fn, base, shade, vis, light); return fn
    return deco

def lookup(name):
    if name in MATS: return MATS[name]
    k, _, c = name.partition(":")
    if k == "c": return (None, c, 0.0, True, 0.90)
    if k == "f": return (None, c, -9, False, 9)         # flat unlit
    if k == "m": return (None, c, 0.0, True, 0.72)      # metal: larger highlight
    raise KeyError(name)


def cel(ps, parts, lw_units, w_out=3.0, w_in=1.7, w_thin=1.1, sticker=0.0, S=4, jump=0.07, dot=None, ink=INK, rough=None, spot=0.0, hatch=None, res=1, at=(0, 0)):
    """Returns premultiplied RGBA at supersampled size. Widths are in output pixels; S is supersampling. res scales the clean-up filters and the pencil texture.
    at is where the top left pixel sits in the whole picture, so patterns line up when only part of it was rendered."""
    pid = ps["pid"]; h, w = pid.shape; on = pid > 0
    ndl = ps["n"] @ ps["light"]
    vis = ps["lit"] > np.maximum(ndl, 0) * 0.5
    vis |= ndl < 0.06                                     # terminator acne: the band threshold decides there
    vis = nd.uniform_filter(vis.astype(np.float32), 2 * S * res - 1) > 0.5
    tone = np.ones((h, w), int); col = np.zeros((h, w), int); line = np.zeros((h, w), bool); flat = np.zeros((h, w), bool)
    groups = {}; gmap = np.zeros(len(parts) + 1, int)
    for i, p in enumerate(parts): gmap[i + 1] = groups.setdefault(p.group, len(groups) + 1)
    order = {}
    for i, p in enumerate(parts): order.setdefault((p.mat, round(p.scale, 3)), []).append(i + 1)
    lut = np.zeros(len(parts) + 1, int)
    for k, ids in enumerate(order.values()): lut[ids] = k + 1
    key = lut[pid].ravel(); srt = np.argsort(key, kind="stable"); cuts = np.searchsorted(key[srt], np.arange(1, len(order) + 2))
    for k, (m, sc) in enumerate(order):
        ii = srt[cuts[k]:cuts[k + 1]]
        if not len(ii): continue
        fn, base, th, usevis, hi = lookup(m)
        P = Paint(ps["rest"].reshape(-1, 3)[ii], ps["back"].ravel()[ii], lw_units / sc, base)
        P.nl = ndl.ravel()[ii]
        if fn: fn(P)
        col.ravel()[ii] = P.col; line.ravel()[ii] = P.line; flat.ravel()[ii] = P.flat
        n = ndl.ravel()[ii]; v = vis.ravel()[ii] | (not usevis)
        tn = np.where((n < th) | ~v, 0, np.where(n > hi, 2, 1))
        if dot is not None and th > -5:                    # Ben-Day transition between the lit and shadow bands
            yy, xx = np.divmod(ii, w); xx, yy = xx + at[0], yy + at[1]; band = np.clip((n - th) / dot[1], 0, 1)
            tn = np.where(v & (n >= th) & (band < 1) & dots(xx / S, yy / S, dot[0], 0.62 * (1 - band)), 0, tn)
        if spot > 0 and th > -5: P.line = P.line | (n < th - spot); line.ravel()[ii] = P.line
        tone.ravel()[ii] = tn
    tone[(tone == 2) & (nd.uniform_filter((tone == 2).astype(np.float32), 5 * S * res) < 0.4)] = 1      # no highlight slivers
    tone[flat] = 1
    rgb = TONES[col, tone]
    if hatch is not None:                                 # pencil scribble instead of a flat shadow
        yy, xx = np.mgrid[at[1]:at[1] + h, at[0]:at[0] + w] / (S * res)
        hh = ((xx + yy * 0.75 + 1.2 * np.sin(yy * 0.5)) % hatch) < 0.95
        rgb[(tone == 0) & on & hh & ~flat] = TONES[IDX["pgrey"], 1]
    g = gmap[pid]; z = ps["z"]
    thick = np.zeros((h, w), bool); thin = np.zeros((h, w), bool)
    for ax in (0, 1):
        a = [slice(None)] * 2; b = [slice(None)] * 2; a[ax] = slice(0, -1); b[ax] = slice(1, None); a, b = tuple(a), tuple(b)
        both = on[a] & on[b]; dz = np.abs(z[a] - z[b]); gd = both & (g[a] != g[b])
        t1 = gd & (dz > jump); t2 = gd & ~t1
        c = [slice(None)] * 2; c[ax] = slice(2, None); m_ = [slice(None)] * 2; m_[ax] = slice(1, -1); d_ = [slice(None)] * 2; d_[ax] = slice(0, -2)
        c, m_, d_ = tuple(c), tuple(m_), tuple(d_)
        crease = on[c] & on[m_] & on[d_] & (g[c] == g[d_]) & (np.abs(z[c] + z[d_] - 2 * z[m_]) > jump)
        thick[a] |= t1; thick[b] |= t1; thin[a] |= t2; thin[b] |= t2; thick[m_] |= crease
    def near(m, width):
        return nd.distance_transform_edt(~m) <= width * S / 2 if m.any() else m
    line |= near(thick, w_in) | near(thin, w_thin)
    rgb[line] = ink
    alpha = on.astype(float); rgb[~on] = 0
    if w_out > 0:
        d, (iy, ix) = nd.distance_transform_edt(~on, return_indices=True)
        yy, xx = np.mgrid[0:h, 0:w]; dx, dy = xx - ix, yy - iy; r = np.hypot(dx, dy) + 1e-6
        wo = w_out * (1 + 0.16 * (dx * 0.6 + dy * 0.8) / r)          # brush weight: heavier away from the light
        if rough is not None: wo = wo * rough((xx + at[0]) / (S * res), (yy + at[1]) / (S * res))
        o = ~on & (d <= wo * S); rgb[o] = ink; alpha[o] = 1
        if sticker > 0:
            s = ~on & ~o & (d <= (w_out + sticker) * S); rgb[s] = 1; alpha[s] = 1
    return np.dstack([rgb * alpha[..., None], alpha])

def down(img, S):
    h, w = img.shape[0] // S, img.shape[1] // S
    return img[:h * S, :w * S].reshape(h, S, w, S, -1).mean((1, 3))

def straight(pm):
    """Premultiplied -> straight 8-bit RGBA with colour bled under transparent pixels."""
    a = pm[..., 3]; ok = a > 1 / 255
    rgb = np.where(ok[..., None], pm[..., :3] / np.maximum(a, 1e-6)[..., None], 0)
    if ok.any() and not ok.all():
        _, (iy, ix) = nd.distance_transform_edt(~ok, return_indices=True); rgb = rgb[iy, ix]
    out = np.dstack([np.clip(rgb, 0, 1), np.where(ok, a, 0)])
    return (out * 255 + 0.5).astype(np.uint8)
