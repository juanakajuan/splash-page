"""Procedural mesh forms in numpy. Character space: +X right, +Y forward, +Z up, metres."""
import math
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline

TAU = 2 * math.pi


class Part:
    """One surface. C is the rest coordinate painters read; it never moves with the pose."""

    def __init__(self, V, F, C=None, mat="c:white", group=None, flat=False, open_=False, scale=1.0):
        self.V = np.asarray(V, float)
        self.F = F                       # list of (m,3) / (m,4) int arrays
        self.C = self.V.copy() if C is None else np.asarray(C, float)
        self.mat, self.group, self.flat, self.open, self.scale = mat, group or mat, flat, open_, scale

    def xf(self, M):
        self.V = self.V @ M[:3, :3].T + M[:3, 3]
        self.scale *= abs(np.linalg.det(M[:3, :3])) ** (1 / 3)
        return self

    def warp(self, fn):
        self.V = fn(self.V)
        return self

    def bump(self, c, r, d):
        """Push surface near c by vector d with a gaussian of radius r (scalar or xyz)."""
        q = (self.V - np.asarray(c)) / np.asarray(r)
        self.V = self.V + np.exp(-(q ** 2).sum(1))[:, None] * np.asarray(d, float)
        return self

    def oriented(self):
        """Faces wound outward for closed parts."""
        if self.open:
            return self.F
        vol = 0.0
        c = self.V.mean(0)
        for f in self.F:
            a, b, d = (self.V[f[:, i]] - c for i in range(3))
            vol += np.einsum("ij,ij->", a, np.cross(b, d))
            if f.shape[1] == 4:
                e = self.V[f[:, 3]] - c
                vol += np.einsum("ij,ij->", a, np.cross(d, e))
        return self.F if vol >= 0 else [f[:, ::-1] for f in self.F]


# ---- matrices
def T(x=0, y=0, z=0):
    M = np.eye(4); M[:3, 3] = (x, y, z); return M

def S(x, y=None, z=None):
    y = x if y is None else y; z = x if z is None else z
    return np.diag([x, y, z, 1.0])

def R(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); M = np.eye(4)
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axis]
    M[i, i] = M[j, j] = c; M[i, j] = -s; M[j, i] = s
    return M

def norm(v):
    v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-12)

def frame(origin, z, ref=(0, 1, 0)):
    """Matrix whose Z axis points along z and whose Y leans to ref."""
    z = norm(z); y = np.asarray(ref, float) - np.dot(ref, z) * z
    if np.linalg.norm(y) < 1e-6:
        y = np.array([0.0, 0.0, 1.0]) - z[2] * z
    y = norm(y); M = np.eye(4)
    M[:3, 0] = np.cross(y, z); M[:3, 1] = y; M[:3, 2] = z; M[:3, 3] = origin
    return M

def at(M, p):
    return M[:3, :3] @ np.asarray(p, float) + M[:3, 3]


# ---- surfaces
def _skin_rings(rings, closed=True):
    """rings: (k, nu, 3) plus poles at both ends."""
    k, nu = rings.shape[:2]
    V = rings.reshape(-1, 3)
    i = np.arange(k - 1)[:, None] * nu
    j = np.arange(nu)[None]
    a = i + j; b = i + (j + 1) % nu
    F = [np.stack([a, b, b + nu, a + nu], -1).reshape(-1, 4)]
    if closed:
        n = len(V)
        V = np.vstack([V, rings[0].mean(0), rings[-1].mean(0)])
        j = np.arange(nu); jn = (j + 1) % nu; o = (k - 1) * nu
        F.append(np.stack([jn, j, np.full(nu, n)], -1))
        F.append(np.stack([o + j, o + jn, np.full(nu, n + 1)], -1))
    return V, F

def loft(rings, mat, nu=40, sub=6, group=None, flat=False, round_ends=True):
    """rings: (z, rx, ry_front, ry_back, cx, cy, n) with trailing values optional; smooth between them."""
    full = []
    for r in rings:
        r = list(r)
        if len(r) == 2: r += [r[1], r[1]]
        if len(r) == 3: r += [r[2]]
        full.append(r + [0, 0, 2][len(r) - 4:])
    A = np.array(full, float)
    t = np.arange(len(A))
    tt = np.linspace(0, len(A) - 1, (len(A) - 1) * sub + 1)
    A = PchipInterpolator(t, A)(tt)
    if round_ends:
        def cap(row, d):
            r = min(row[1], (row[2] + row[3]) / 2); out = []
            for a in (0.3, 0.6, 0.85, 0.97):
                q = row.copy(); q[1:4] *= math.sqrt(1 - a * a * 0.98); q[0] += d * r * a * 0.35; out.append(q)
            return out
        A = np.vstack([cap(A[0], -1)[::-1], A, cap(A[-1], 1)])
    u = np.linspace(0, TAU, nu, endpoint=False)
    c, s = np.cos(u)[None], np.sin(u)[None]
    e = 2 / A[:, 6:7]
    x = A[:, 1:2] * np.sign(c) * np.abs(c) ** e + A[:, 4:5]
    ry = np.where(s > 0, A[:, 2:3], A[:, 3:4])
    y = ry * np.sign(s) * np.abs(s) ** e + A[:, 5:6]
    z = np.repeat(A[:, 0:1], nu, 1)
    V, F = _skin_rings(np.stack([x, y, z], -1))
    return Part(V, F, mat=mat, group=group, flat=flat)

def smooth_path(pts, n=28, k=3):
    P = np.asarray(pts, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    s = np.linspace(0, d[-1], n)
    Q = np.stack([np.interp(s, d, P[:, i]) for i in range(3)], -1)
    for _ in range(k):
        Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
    return Q

def spline_path(pts, n=28):
    P = np.asarray(pts, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    return CubicSpline(d, P, bc_type="natural")(np.linspace(0, d[-1], n))

def tube(Q, prof, mat, nu=20, group=None, s0=0.0, s1=1.0, ref=(0, 1, 0), asp=1.0, cap0=1.0, cap1=1.0, flat=False, n=2.0):
    """Sweep along path Q. prof: [(s, r)] or a radius. asp squashes along the ref axis. C = (angle, s, r)."""
    Q = np.asarray(Q, float)
    sQ = np.linspace(0, 1, len(Q))
    if s0 > 0 or s1 < 1:
        ss = np.linspace(s0, s1, len(Q))
        Q = np.stack([np.interp(ss, sQ, Q[:, i]) for i in range(3)], -1); sQ = ss
    if np.isscalar(prof): prof = [(0, prof), (1, prof)]
    ps, pr = np.array(prof, float).T
    r = PchipInterpolator(ps, pr)(np.clip(sQ, ps[0], ps[-1])) if len(ps) > 1 else np.full(len(Q), pr[0])
    r = np.maximum(r, 1e-4)
    t = np.gradient(Q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12
    y = np.asarray(ref, float); Y = []
    for ti in t:
        y = y - np.dot(y, ti) * ti
        if np.linalg.norm(y) < 1e-4: y = np.cross(ti, [1, 0.1, 0.2])
        y = norm(y); Y.append(y)
    Y = np.array(Y); X = np.cross(Y, t)
    rows = []
    for a in (0.96, 0.8, 0.55, 0.28):
        rows.append((Q[0] - t[0] * r[0] * a * cap0, X[0], Y[0], r[0] * math.sqrt(1 - a * a), sQ[0]))
    if cap0 <= 0: rows = []
    for i in range(len(Q)): rows.append((Q[i], X[i], Y[i], r[i], sQ[i]))
    if cap1 > 0:
        for a in (0.28, 0.55, 0.8, 0.96):
            rows.append((Q[-1] + t[-1] * r[-1] * a * cap1, X[-1], Y[-1], r[-1] * math.sqrt(1 - a * a), sQ[-1]))
    u = np.linspace(-math.pi, math.pi, nu, endpoint=False)
    e = 2 / n
    cu = np.sign(np.sin(u)) * np.abs(np.sin(u)) ** e; su = np.sign(np.cos(u)) * np.abs(np.cos(u)) ** e
    rings = np.array([q + rr * (cu[:, None] * x + asp * su[:, None] * yy) for q, x, yy, rr, _ in rows])
    C = np.array([np.stack([u, np.full(nu, sv), np.full(nu, rr)], -1) for *_, rr, sv in rows])
    V, F = _skin_rings(rings)
    C = np.vstack([C.reshape(-1, 3), [0, rows[0][4], 0], [0, rows[-1][4], 0]])
    return Part(V, F, C, mat=mat, group=group, flat=flat)

def ball(c, r, mat, group=None, nu=28, nv=16, flat=False, n=2.0):
    """Ellipsoid (or rounded box for n>2). C is the unit-space position."""
    r = np.broadcast_to(np.asarray(r, float), 3)
    v = np.linspace(-math.pi / 2, math.pi / 2, nv + 2)[1:-1]
    u = np.linspace(0, TAU, nu, endpoint=False)
    pw = lambda a: np.sign(a) * np.abs(a) ** (2 / n)
    rings = np.stack([pw(np.cos(v))[:, None] * pw(np.cos(u))[None], pw(np.cos(v))[:, None] * pw(np.sin(u))[None],
                      np.repeat(pw(np.sin(v))[:, None], nu, 1)], -1)
    V, F = _skin_rings(rings)
    V[-2] = (0, 0, -1); V[-1] = (0, 0, 1)
    p = Part(V * r + np.asarray(c, float), F, V, mat=mat, group=group, flat=flat)
    p.scale = float(r.mean())
    return p

def box(c, size, mat, bevel=0.15, group=None, flat=True, taper=1.0):
    """Chamfered box; size full extents, bevel as a fraction of the smallest side, taper scales the top. C is metric."""
    h = np.asarray(size, float) / 2; b = bevel * h.min() * 2
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                g = np.array([sx, sy, sz])
                for k in range(3):
                    q = h - b; q = q.copy(); q[k] = h[k]; pts.append(g * q)
    V = np.array(pts)
    from scipy.spatial import ConvexHull
    hull = ConvexHull(V)
    V0 = V.copy()
    k = 1 + (taper - 1) * (V[:, 2] / h[2] + 1) / 2
    V[:, 0] *= k; V[:, 1] *= k
    return Part(V + np.asarray(c, float), _hull_faces(hull), V0, mat=mat, group=group, flat=flat)

def _hull_faces(hull):
    F = hull.simplices.copy(); c = hull.points.mean(0)
    for i, f in enumerate(F):
        a, b, d = hull.points[f]
        if np.dot(np.cross(b - a, d - a), a - c) < 0: F[i] = f[::-1]
    return [F]

def rock(c, r, mat, seed=0, n=26, group=None, squash=(1, 1, 1)):
    """Faceted boulder: hull of jittered points. C is unit-space."""
    from scipy.spatial import ConvexHull
    g = np.random.default_rng(seed)
    i = np.arange(n) + 0.5
    ph = np.arccos(1 - 2 * i / n); th = math.pi * (1 + 5 ** 0.5) * i
    V = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], -1)
    V += g.normal(0, 0.09, V.shape); V *= (0.93 + 0.1 * g.random(n))[:, None]
    hull = ConvexHull(V)
    p = Part(V * r * np.asarray(squash) + np.asarray(c, float), _hull_faces(hull), V, mat=mat, group=group, flat=True)
    p.scale = float(np.mean(r))
    return p

def sheet(fn, mat, nu=33, nv=25, group=None, outer=(0, -1, 0)):
    """Open surface from fn(u in -1..1, v in 0..1) -> xyz arrays. C = (u, v, 0). Front faces look along outer."""
    u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv))
    P = np.stack(np.broadcast_arrays(*fn(u, v)), -1).reshape(-1, 3)
    i = np.arange(nv - 1)[:, None] * nu + np.arange(nu - 1)[None]
    F = np.stack([i, i + 1, i + nu + 1, i + nu], -1).reshape(-1, 4)
    a, b, d = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
    if np.dot(np.cross(b - a, d - a).sum(0), np.asarray(outer, float)) < 0: F = F[:, ::-1]
    return Part(P, [F], np.stack([u, v, u * 0], -1).reshape(-1, 3), mat=mat, group=group, open_=True)

def slab(poly, thick, mat, group=None):
    """Extrude a 2D polygon (x, z) along Y. Ear-free fan needs star-shaped input about its centroid. C = (x, y, z)."""
    P = np.asarray(poly, float); n = len(P); h = thick / 2; c = P.mean(0)
    A = np.c_[P[:, 0], np.full(n, -h), P[:, 1]]; B = np.c_[P[:, 0], np.full(n, h), P[:, 1]]
    V = np.vstack([A, B, [c[0], -h, c[1]], [c[0], h, c[1]]])
    j = np.arange(n); k = (j + 1) % n
    F = [np.stack([j, k, k + n, j + n], -1), np.stack([k, j, np.full(n, 2 * n)], -1), np.stack([j + n, k + n, np.full(n, 2 * n + 1)], -1)]
    return Part(V, F, mat=mat, group=group, flat=True)

def ribbon(Q, widths, thick, mat, side=(1, 0, 0), group=None):
    """Flat tapered strip along Q; widths [(s, w)]. C = (across, s, 0)."""
    Q = np.asarray(Q, float); s = np.linspace(0, 1, len(Q))
    w = np.interp(s, *np.array(widths, float).T)
    t = np.gradient(Q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    X = np.asarray(side, float) - (t @ np.asarray(side, float))[:, None] * t; X /= np.linalg.norm(X, axis=1)[:, None]
    N = np.cross(X, t) * thick / 2
    rings = np.stack([Q - X * w[:, None] - N, Q + X * w[:, None] - N, Q + X * w[:, None] + N, Q - X * w[:, None] + N], 1)
    V, F = _skin_rings(rings)
    C = np.stack([np.tile([-1, 1, 1, -1], len(Q)), np.repeat(s, 4), np.zeros(4 * len(Q))], -1)
    return Part(V, F, np.vstack([C, [0, 0, 0], [0, 1, 0]]), mat=mat, group=group)

def two_bone(a, c, l1, l2, pole):
    """Middle joint for a limb from a to c; also returns c clamped to reach."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    d = c - a; L = np.linalg.norm(d); m = (l1 + l2) * 0.995
    if L > m: c = a + d * m / L; d = c - a; L = m
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    h = math.sqrt(max(l1 * l1 - x * x, 0)); dn = d / L
    p = np.asarray(pole, float); p = norm(p - np.dot(p, dn) * dn)
    return a + dn * x + p * h, c

def blend_xf(part, M0, M1, z0, z1):
    """Skin between two transforms by rest height."""
    w = np.clip((part.V[:, 2] - z0) / (z1 - z0), 0, 1); w = (w * w * (3 - 2 * w))[:, None]
    h = np.c_[part.V, np.ones(len(part.V))]
    part.V = (h @ M0.T)[:, :3] * (1 - w) + (h @ M1.T)[:, :3] * w
    return part
