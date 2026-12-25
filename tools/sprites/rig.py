"""Biped skeleton, gait and the limb/boot/fist forms most characters share."""
import math
import numpy as np
from geo import *

sin = lambda t: math.sin(TAU * t)
cos = lambda t: math.cos(TAU * t)


class View:
    """Which way a hero is turned, in degrees: 0 faces the camera, 90 screen right, 180 away. Cape and head follow it smoothly."""
    def __init__(s, yaw):
        a = (yaw + 180) % 360 - 180
        k = min(max((abs(a) - 48) / 84, 0), 1)
        s.back = k * k * (3 - 2 * k)                                     # 0 while the front shows, 1 once the back does
        s.side = min(max(math.sin(math.radians(a)) / math.sin(math.radians(48)), -1), 1)

    def mix(s, front, back): return front + (back - front) * s.back


def gait(p, stride, lift, pitch=(28, -42), duty=0.5):
    """Foot (forward, height, pitch) at phase p; planted for the first part of the cycle."""
    p %= 1
    if p < duty:
        k = p / duty; a = pitch[0] * max(0, 1 - k * 5) + pitch[1] * max(0, (k - 0.72) / 0.28)
        return stride * (1 - 2 * k), 0.0, a
    k = (p - duty) / (1 - duty); e = k * k * (3 - 2 * k)
    return stride * (2 * e - 1), lift * math.sin(math.pi * k) ** 0.9, pitch[1] * (1 - k) ** 1.5 + pitch[0] * k


class Pose:
    """Plain numbers, one instant of one clip."""
    def __init__(s, **k):
        s.root = (0, 0, 0); s.lean = 0; s.hip_yaw = 0; s.hip_roll = 0; s.chest_yaw = 0; s.chest_roll = 0; s.chest_lean = 0
        s.head = (0, 0, 0)                       # yaw, pitch up, roll in degrees
        s.arm = {-1: (0, 12, 20), 1: (0, 12, 20)}   # swing, abduct, elbow[, forearm inward] or {"to":xyz,"pole":xyz}
        s.foot = {-1: (0, 0, 0), 1: (0, 0, 0)}
        s.knee = (1, 0.1)                        # which way knees point: forward, up
        s.t = 0.0; s.wind = 0.3; s.__dict__.update(k)


def walk(t, stride=0.34, lift=0.16, bob=0.05, lean=6, swing=38, elbow=40, abduct=14, sway=0.02, twist=10, head=(-14, 8, 0), wind=0.6, run=0):
    """t in 0..1 is one full cycle (two steps)."""
    P = Pose(t=t, wind=wind)
    P.foot = {1: gait(t, stride, lift), -1: gait(t + 0.5, stride, lift)}
    P.root = (sway * sin(t), 0, bob * (math.cos(2 * TAU * (t - 0.02 + 0.5)) * 0.5 - 0.35) + run)
    P.lean = lean; P.hip_yaw = twist * 0.6 * cos(t); P.chest_yaw = -twist * cos(t)
    P.hip_roll = 3 * sin(t); P.chest_roll = -3 * sin(t)
    P.head = (head[0], head[1] + 2 * math.cos(2 * TAU * t), head[2] + 2 * sin(t))
    a = cos(t)
    P.arm = {1: (-swing * a, abduct, elbow + 14 * max(0, -a) * 1), -1: (swing * a, abduct, elbow + 14 * max(0, a))}
    return P


def idle(t, head=(-14, 8, 0), arm=(4, 18, 24), breathe=0.018, wind=0.25, splay=0.0):
    P = Pose(t=t, wind=wind)
    b = sin(t)
    P.root = (0.012 * cos(t), 0, -0.02 + breathe * b); P.chest_lean = -1.5 * b
    P.head = (head[0] + 3 * cos(t), head[1] + 1.5 * b, head[2]); P.lean = 1
    P.arm = {k: (arm[0] - 2 * b, arm[1] + 2.5 * b, arm[2] + 3 * b) + tuple(arm[3:]) for k in (-1, 1)}
    P.foot = {1: (0.06 + splay, 0, 0), -1: (-0.05 - splay, 0, 0)}
    return P


def surge(t):
    """How far into the dash pose a hero is: snaps out, holds, eases back."""
    return float(np.interp(t, (0, .125, .25, .625, .75, .875, 1), (.40, .85, 1, 1, .85, .45, 0)))

def dash(t, lean, head, hip, ah, shift=0.0, rise=0.0):
    """The body tips over until it lies along the way it is going, legs streaming out behind. Plays once."""
    q = surge(t); P = Pose(t=t); P.lean = lean * q; P.root = (0, -shift * q, rise * q); P.head = head
    a = math.radians(P.lean); leg = (hip - ah) * .97
    P.knee = (math.cos(a), -math.sin(a)); P.foot = {}
    for k in (-1, 1):
        kick = .05 * sin(2 * t + (k > 0) * .5) * q; b = a + kick; pit = -(P.lean + 48 * q)
        M = R("x", pit); low = min(at(M, (0, e, -ah))[2] for e in (-.8 * ah, 1.6 * ah))      # Rig rests the lowest point of the boot on the given height
        P.foot[k] = (P.root[1] - math.sin(b) * leg * (1 - .10 * (k > 0) * q), P.root[2] + hip - math.cos(b) * leg + low, pit)
    return P

def hover(t, head, wind=.25, bob=.0):
    """Airborne and at rest: upright, legs hanging loose with the toes down and one knee a little up."""
    P = Pose(t=t, wind=wind); s = sin(t)
    P.root = (0, 0, bob * cos(t)); P.lean = 3 + s; P.chest_lean = -1.5 * s; P.head = (head[0] + 2 * cos(t), head[1] + 1.2 * s, head[2])
    P.foot = {1: (-.05 + .03 * s, .04 + .015 * cos(t), -46), -1: (-.09 - .03 * s, .20 - .02 * cos(t), -52)}
    return P


class Rig:
    """dims: hip height, hip half width, torso length to shoulder line, shoulder half width, upper/fore arm, foot height."""
    def __init__(s, P, hip=1.0, hw=0.13, torso=0.68, sw=0.36, up=0.32, fore=0.30, ah=0.10, foot_x=None, neck=0.14, hipdrop=0.02, toe=8, sy=0.0):
        s.P = P; s.hip, s.torso = hip, torso
        s.pelvis = T(*P.root) @ T(0, 0, hip - hipdrop) @ R("x", -P.lean) @ R("z", P.hip_yaw) @ R("y", P.hip_roll)
        s.chest0 = T(*P.root) @ T(0, 0, hip - hipdrop) @ R("x", -P.lean - P.chest_lean) @ R("z", P.chest_yaw) @ R("y", P.chest_roll)
        nk = at(s.chest0, (0, 0, torso + neck))
        s.head = T(*nk) @ R("z", P.head[0]) @ R("x", P.head[1]) @ R("y", P.head[2])
        s.sh, s.el, s.ha, s.hipj, s.kn, s.ank, s.footM = {}, {}, {}, {}, {}, {}, {}
        for k in (-1, 1):
            s.sh[k] = at(s.chest0, (k * sw, sy, torso - 0.05))
            a = P.arm[k]
            if isinstance(a, dict):
                h = np.asarray(a["to"], float); h = at(s.chest0, h) if a.get("local") else h
                s.el[k], s.ha[k] = two_bone(s.sh[k], h, up, fore, a.get("pole", (k * 0.6, -1, -0.4)))
            else:
                th, ab, el = (math.radians(q) for q in a[:3]); inn = math.radians(a[3] if len(a) > 3 else 10)
                d = np.array([k * math.sin(ab), math.sin(th) * math.cos(ab), -math.cos(th) * math.cos(ab)])
                t2 = th + el
                f = np.array([k * math.sin(ab) * 0.7 - k * math.sin(inn) * math.sin(el), math.sin(t2), -math.cos(t2)]); f = norm(f)
                Q = s.chest0[:3, :3]
                s.el[k] = s.sh[k] + Q @ d * up; s.ha[k] = s.el[k] + Q @ f * fore
            y, z, pit = P.foot[k][:3]; fx = (foot_x if foot_x is not None else hw * 0.85) + (P.foot[k][3] if len(P.foot[k]) > 3 else 0)
            M = R("z", -k * toe) @ R("x", pit)
            low = min(at(M, (0, q, -ah))[2] for q in (-0.08 * ah / 0.1, 0.16 * ah / 0.1))
            s.footM[k] = T(k * fx + P.root[0] * 0.3, y, z - low) @ M
            s.hipj[k] = at(s.pelvis, (k * hw, 0, 0)); s.ank[k] = s.footM[k][:3, 3].copy()
            l = (hip - ah) * 0.52
            s.kn[k], s.ank[k] = two_bone(s.hipj[k], s.ank[k], l, l, (k * 0.25, *P.knee))

    def arm_path(s, k, n=30, sm=3): return smooth_path([s.sh[k], s.el[k], s.ha[k]], n, sm)
    def leg_path(s, k, n=30, sm=3): return smooth_path([s.hipj[k], s.kn[k], s.ank[k]], n, sm)
    def hand(s, k, thumb_up=0.35):
        """Hand frame: Z along the forearm, Y towards the thumb side (forward/up)."""
        z = norm(s.ha[k] - s.el[k]); return frame(s.ha[k], z, (-k * 0.5, 0.75, thumb_up + 0.4 * max(z[1], 0)))


def limb(Q, prof, mat, group, s0=0.0, s1=1.0, **kw):
    return tube(Q, prof, mat, group=group, s0=s0, s1=s1, **kw)

def boot(M, mat, L=0.32, W=0.085, ah=0.10, H=0.09, group=None, sole=None, toe=1.0):
    """Shoe with a flat sole; M is the ankle frame."""
    k = L / 0.32
    p = loft([(-0.085 * k, W * .6, H * .6, ah), (-0.05 * k, W * .92, H * 1.05, ah), (0.03 * k, W * .95, H * 1.1, ah), (0.12 * k, W * 1.12 * toe, H * .55, ah),
              (0.19 * k, W * 1.05 * toe, H * .15, ah), (0.235 * k, W * .72 * toe, -H * .15, ah)], mat, nu=24, sub=3, group=group)
    V = p.V.copy(); p.V = np.stack([V[:, 0], V[:, 2], np.maximum(V[:, 1], -ah)], -1); p.C = p.V.copy()
    out = [p.xf(M)]
    return out

def fist(M, r, mat, group, k=1, detail=True, open_=False, thumb=True):
    """Chunky cartoon fist; fingers curl towards -X*k (palm side)."""
    out = []
    p = ball((0, 0, 0.75 * r), (0.62 * r, 0.92 * r, 0.85 * r), mat, group=group, n=2.7)
    out.append(p.xf(M))
    if detail:
        for i in range(4):
            y = (0.66 - i * 0.44) * r; q = 1.0 - 0.10 * abs(i - 1.2)
            Q = smooth_path([(k * 0.45 * r, y, 0.75 * r), (k * 0.42 * r, y * 1.02, 1.55 * r * q), (-k * 0.45 * r, y * 1.02, 1.6 * r * q), (-k * 0.62 * r, y, 0.75 * r)], 16, 2)
            out.append(tube(Q, 0.27 * r, mat, nu=14, group=f"{group}f{i}").xf(M))
    if thumb:
        Q = smooth_path([(0, 0.7 * r, 0.25 * r), (-k * 0.35 * r, 1.1 * r, 0.8 * r), (-k * 0.8 * r, 0.75 * r, 1.25 * r)], 12, 2)
        out.append(tube(Q, [(0, .34 * r), (1, .26 * r)], mat, nu=14, group=group + "t").xf(M))
    return out

def open_hand(M, r, mat, group, k=1, spread=1.0):
    out = [ball((0, 0, 0.7 * r), (0.38 * r, 0.8 * r, 0.8 * r), mat, group=group, n=2.5).xf(M)]
    for i in range(4):
        y = (0.62 - i * 0.42) * r; a = (0.3 - i * 0.2) * spread
        Q = smooth_path([(0, y, 1.1 * r), (0, y + a * r * .7, 1.8 * r), (-k * .25 * r, y + a * r * 1.2, 2.35 * r - abs(i - 1.3) * .15 * r)], 12, 2)
        out.append(tube(Q, [(0, .25 * r), (1, .19 * r)], mat, nu=12, group=group).xf(M))
    Q = smooth_path([(0, 0.5 * r, 0.3 * r), (-k * .2 * r, 1.15 * r, 0.75 * r), (-k * .3 * r, 1.45 * r, 1.25 * r)], 12, 2)
    out.append(tube(Q, [(0, .3 * r), (1, .22 * r)], mat, nu=12, group=group).xf(M))
    return out

def cape(rig, L, w0, w1, mat, group="cape", top=0.72, back=0.17, wind=0.6, t=0.0, folds=3.0, amp=0.05, hem=None, flare=1.0, drop=1.0, nu=49, nv=33, flip=0.0, curl=0.35, twist=0.0, along=False):
    """Cloth surface hung from the shoulders; wind 0 hangs, 1 streams straight back. Loops over t."""
    M = rig.chest0
    A = np.linspace(0, 1, 60)
    ang = lambda v: np.radians(12 + 70 * wind) * (0.35 + 0.65 * np.sin(np.clip(v, 0, 1) * math.pi * 0.55))
    sy = np.r_[0, np.cumsum(np.sin(ang(A[1:])) / 59)]; sz = np.r_[0, np.cumsum(np.cos(ang(A[1:])) / 59)]
    def fn(u, v):
        ve = v * (1 + (hem(u) if hem else 0))
        w = w0 + (w1 - w0) * np.sin(np.clip(ve, 0, 1.2) * math.pi / 2) ** 0.9
        ph = TAU * (t - ve * 0.9)
        x = u * w + 0.05 * L * ve * np.sin(ph + 0.6)
        wrap = np.cos(u * math.pi / 2)                                  # hugs the shoulders at the top
        y = -(back * (0.25 + 0.75 * wrap) + L * np.interp(ve, A, sy)) + curl * w * (1 - wrap) * ve * 0.5
        y = y + ve ** 0.8 * amp * np.cos(u * math.pi * folds + 0.8 * np.sin(ph)) * flare - ve * 0.10 * L * (0.4 + wind) * np.sin(ph)
        y = y - twist * u * w * np.minimum(ve * 1.6, 1)                 # shear so the cloth turns towards the camera
        z = top + 0.05 * (1 - np.abs(u)) * (1 - ve) - L * drop * np.interp(ve, A, sz) + ve * 0.05 * L * np.cos(ph + 1.0)
        z = z - flip * ve ** 3
        return x, y, z
    p = sheet(fn, mat, nu, nv, group=group)
    H = np.c_[p.V, np.ones(len(p.V))]
    w = np.clip(p.C[:, 1:2] * 1.6, 0, 1)                               # top follows the chest, hem follows only the root
    base = M if along else T(*rig.P.root) @ T(0, 0, rig.hip)           # along: streams down the back, whichever way that points
    p.V = (H @ M.T)[:, :3] * (1 - w) + (H @ base.T)[:, :3] * w
    p.V[:, 2] = np.maximum(p.V[:, 2], 0.04)
    return p
