"""Reusable face decals drawn in head space (x right, z up, front y>0), all sizes in metres of the head model."""
import numpy as np
from ink import *

def eye(P, m, cx, cz, w, h, slant=0, look=(0.25, 0.0), white="white", iris=None, pupil=0.42, lid=1.8, mask=None, pu="ink"):
    """Almond eye with a heavy upper lid. slant>0 raises the outer corner; side from the sign of cx."""
    k = np.sign(cx) or 1; a = np.radians(slant) * k
    u = (P.x - cx) * np.cos(a) + (P.z - cz) * np.sin(a); v = -(P.x - cx) * np.sin(a) + (P.z - cz) * np.cos(a)
    d = np.maximum(ell(u, v, 0, -h * 0.35, w, h * 1.35), ell(u, v, 0, h * 0.35, w, h * 1.35))
    d = np.where(m, d, 1.0)
    P.fill(d < 0, white, True)
    if pupil:
        px, pz = cx + look[0] * w, cz + look[1] * h
        if iris: P.fill((d < 0) & (ell(P.x, P.z, px, pz, h * pupil * 1.55) < 0), iris, True)
        P.fill((d < 0) & (ell(P.x, P.z, px, pz, h * pupil) < 0), pu, True)
        P.fill((d < 0) & (ell(P.x, P.z, px - h * .22, pz + h * .28, h * .17) < 0), "white", True)
    P.ink(np.abs(d) < P.lw * 0.45)
    P.ink((np.abs(d) < P.lw * lid * .75) & (v > 0))
    return d

def white_eye(P, m, cx, cz, w, h, slant=14, cut=0.35, col="white", rim=1.0):
    """Blank hero-mask eye: a flat-topped wedge."""
    k = np.sign(cx); s = np.tan(np.radians(slant))
    pts = [(cx - k * w, cz - h * .1 - s * w), (cx - k * w * .55, cz - h * .62), (cx + k * w * .35, cz - h * .5), (cx + k * w, cz + h * .3 + s * w), (cx + k * w * .8, cz + h * (1 - cut) + s * w * .8), (cx - k * w * .85, cz + h * .25 - s * w * .8)]
    d = np.where(m, poly(P.x, P.z, pts), 1.0); P.fill(d < 0, col, True); P.ink(np.abs(d) < P.lw * rim * .6); return d

def brow(P, m, cx, cz, w, slant, th, col=None, arch=0.25):
    k = np.sign(cx); s = np.tan(np.radians(slant)) * w
    b = m & stroke(P.x, P.z, [(cx - k * w, cz - s), (cx + k * w * .2, cz + s * .35 + w * arch), (cx + k * w, cz + s * .8)], th, taper=(1.0, 0.2))
    if col: P.fill(b, col); 
    else: P.ink(b)

def grin(P, m, cx, cz, w, h, skew=0.0, curl=0.5, teeth=True, lines=0, inner="deepred", tooth="white", fang=0):
    """Open smile: flat top lip, curved bottom, corners pulled up by curl."""
    t = np.linspace(-1, 1, 21); top = cz + curl * h * t * t + skew * h * t; bot = top - h * np.sqrt(np.clip(1 - t * t, 0, 1)) * (1 + .3 * skew * t)
    pts = list(zip(cx + w * t, top)) + list(zip((cx + w * t)[::-1][1:-1], bot[::-1][1:-1]))
    d = np.where(m, poly(P.x, P.z, pts), 1.0); P.fill(d < 0, tooth if teeth else inner, True)
    if lines:
        for q in np.linspace(-1, 1, lines + 2)[1:-1]:
            P.ink((d < 0) & (np.abs(P.x - cx - q * w) < P.lw * .28))
        mid = cz + curl * h * ((P.x - cx) / w) ** 2 + skew * h * (P.x - cx) / w - h * 0.5 * np.sqrt(np.clip(1 - ((P.x - cx) / w) ** 2, 0, 1))
        P.ink((d < 0) & (np.abs(P.z - mid) < P.lw * .28))
    P.ink(np.abs(d) < P.lw * .62)
    return d

def line(P, m, pts, w=1.0, taper=(0.15, 0.15)):
    P.ink(m & stroke(P.x, P.z, pts, P.lw * w, taper=taper))
