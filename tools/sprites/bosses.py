"""Professor Primate, The Tin Tyrant and The Editor. Modelled at about 3 m and scaled up so forms stay easy to reason about."""
from rig import *
from ink import *
from faces import *

def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def key(t, ks):
    """Periodic smooth interpolation of [(time, value or tuple)]."""
    ks = sorted(ks); ks = ks + [(ks[0][0] + 1, ks[0][1])]; t = t % 1
    if t < ks[0][0]: t += 1
    for (a, va), (b, vb) in zip(ks, ks[1:]):
        if a <= t <= b:
            e = ease((t - a) / (b - a)); return tuple(np.asarray(va, float) * (1 - e) + np.asarray(vb, float) * e) if np.ndim(va) else va * (1 - e) + vb * e

def arc(a, b, f, group, r=.02, amp=.12, n=7, mat_="f:lime", seed=0):
    """Jagged electric arc between two points."""
    g = np.random.default_rng(int(round(f * 8)) % 8 * 13 + seed); a, b = np.asarray(a, float), np.asarray(b, float); s = np.linspace(0, 1, n)
    P = a + (b - a) * s[:, None] + g.normal(0, amp, (n, 3)) * np.sin(s * math.pi)[:, None]
    Q = np.array([P[i] * (1 - e) + P[i + 1] * e for i in range(n - 1) for e in (.02, .98)])
    return [tube(Q, r, mat_, nu=7, group=group)]

# ================================================================= Professor Primate
@mat("pp_coat", "coat", shade=.0)
def _(P):
    x, z = P.x, P.z; f = P.y > 0; ax = np.abs(x)
    w = .07 + .42 * np.clip((z - .15) / .85, 0, 1.2); v = f & (ax < w); P.fill(v, "furface"); 
    line(P, v, [(-.02, .74), (-.18, .66), (-.36, .74)], 1.6); line(P, v, [(.02, .74), (.18, .66), (.36, .74)], 1.6); line(P, v, [(0, .95), (0, .6), (0, .2)], 1.2)
    for zz in (.52, .38, .25): line(P, v, [(-.12, zz), (0, zz - .02), (.12, zz)], 1.0)
    P.ink(f & (np.abs(ax - w) < P.lw * .8)); l = f & (ax >= w) & (ax < w + .11) & (z > .50); P.fill(l, "white"); P.ink(f & (np.abs(ax - w) < P.lw * .8)); P.ink(f & (np.abs(ax - w - .11) < P.lw * .5) & (z > .50)); P.ink(f & (np.abs(z - .50) < P.lw * .5) & (ax > w) & (ax < w + .11))
    pk = np.where(f & (x > 0), np.maximum(np.abs(x - .50) - .085, np.abs(z - .42) - .07), 1); P.ink(np.abs(pk) < P.lw * .6)
    for i, c in enumerate(("orange", "green")): P.fill(f & (np.abs(x - .47 - i * .05) < .014) & (z > .47) & (z < .56), c); 
    P.ink(~f & (ax < P.lw * .5) & (z < .55))

@mat("pp_tail", "coat", shade=.02, light=9)
def _(P):
    u, v = P.x, P.y; P.ink((np.abs(u) < .010 + .05 * np.clip(v - .35, 0, 1)) & (v > .30)); P.ink(np.abs(v - .90) < P.lw * .35)
    for k in (-.72, -.34, .34, .72): P.ink(stroke(u, v, [(k * .92, .12), (k * .98, .5), (k, .84)], .030, taper=(.9, .1)))
    P.fill(P.back, "darkpurple")

@mat("pp_head", "fur", shade=-.08, vis=False, light=.93)
def _(P):
    x, y, z = P.x, P.y, P.z; f = y > .0
    fc = np.where(f, np.minimum(np.minimum(ell(x, z, -.082, .055, .108, .085), ell(x, z, .082, .055, .108, .085)), ell(x, z, 0, -.10, .185, .135)), 1); P.fill(fc < 0, "furface"); P.ink(np.abs(fc) < P.lw * .5)
    for k in (-1, 1): line(P, f, [(k * .02, .098), (k * .09, .125), (k * .17, .098)], 3.0, taper=(.8, .3))
    d = eye(P, f, .082, .050, .050, .038, slant=18, look=(.1, -.1), pupil=.45, lid=1.6, white="lime")
    for q in (-1, 1): P.fill(f & (ell(x, z, .0 + q * .030, -.040, .016, .011, -q * 25) < 0), "ink", True)
    line(P, f, [(-.055, -.005), (0, -.022), (.055, -.005)], 1.2)
    g = grin(P, f, .01, -.105, .135, .085, skew=.10, curl=.35, lines=7); 
    for q in (-.085, .10): P.fill(np.where(f, poly(x, z, [(q - .018, -.100), (q + .018, -.100), (q, -.165)]), 1) < 0, "white", True); P.ink(np.abs(np.where(f, poly(x, z, [(q - .018, -.100), (q + .018, -.100), (q, -.165)]), 1)) < P.lw * .4)

@mat("pp_dome", "brain", shade=-.15, vis=False, light=9)
def _(P):
    x, y, z = P.x, P.y, P.z
    # folded brain seen through glass, then the glass shine on top
    w = np.sin(x * 9 + 2.6 * np.sin(y * 6 + z * 3)) + np.sin(y * 8 + 2.4 * np.sin(z * 7 + x * 4)); P.ink(np.abs(w) < P.lw * 2.4); P.ink(np.abs(x) < P.lw * .9)
    P.fill((z < .16), "glass"); P.ink(np.abs(z - .16) < P.lw * .5)
    P.fill(ell(x, z, -.42, .62, .30, .12, 48) < 0, "white", True); P.fill(ell(x, z, .60, .42, .06, .18, -20) < 0, "white", True)

@mat("pp_gaunt", "brass", light=.80)
def _(P):
    s = P.y
    for q in (.12, .88): P.fill(np.abs(s - q) < .055, "orange"); P.ink(np.abs(np.abs(s - q) - .055) < .012)
    for i in range(8): P.ink((np.hypot((P.x - (i - 3.5) * TAU / 8) * .20, (s - .12) * .55) < .016) | (np.hypot((P.x - (i - 3.5) * TAU / 8) * .20, (s - .88) * .55) < .016))

@mat("pp_lens", "red_glow", shade=-9, vis=False, light=9)
def _(P):
    r = np.hypot(P.x, P.z); P.fill(r < .5, "flamein", True); P.fill(ell(P.x, P.z, -.3, .35, .18) < 0, "white", True)

def head_primate(M, t):
    out = [loft([(-.24, .10, .16, .05, 0, .03, 2.4), (-.19, .165, .215, .10, 0, .02, 2.5), (-.08, .205, .205, .17, 0, .02, 2.4), (.03, .205, .165, .20, 0, .01), (.10, .20, .165, .20), (.16, .17, .13, .17)], "pp_head", nu=56, sub=6, group="head")]
    out[0].bump((0, .17, .098), (.17, .07, .03), (0, .055, .01)).bump((0, .20, -.10), (.13, .10, .08), (0, .055, 0))
    out.append(tube([(.205 * math.sin(a), .20 * math.cos(a) - .012, .150 + .012 * math.cos(a)) for a in np.linspace(0, TAU, 41)], .034, "m:brass", nu=12, group="rim"))
    out.append(ball((0, -.012, .165), (.190, .188, .205), "pp_dome", group="dome", nu=48, nv=28))
    out.append(tube([(-.082, .15, .055), (-.082, .255, .055)], .064, "m:brass", nu=24, group="mono", cap0=.1, cap1=.12)); out.append(ball((-.082, .262, .055), (.050, .018, .050), "pp_lens", group="monol", nu=22, nv=10))
    for k in (-1, 1): out.append(ball((k * .205, -.02, .02), (.032, .045, .055), "c:furface", group=f"ear{k}", nu=14, nv=9)); out.append(tube([(k * .16, -.03, .20), (k * .235, -.05, .30), (k * .235, -.05, .38)], .013, "c:darksteel", nu=8, group=f"el{k}")); out.append(ball((k * .235, -.05, .40), .030, "f:lime" if (int(round(t * 8)) + (k > 0)) % 2 else "c:green", group=f"elb{k}", nu=12, nv=8))
    out += arc(at(np.eye(4), (-.235, -.05, .40)), (.235, -.05, .40), t, "harc", r=.011, amp=.045, n=8)
    for p in out: p.xf(M)
    return out

def primate(clip, t, view, hi=False, pose=None):
    if pose: P = pose
    elif clip == "walk":                                    # knuckle walk: fists plant opposite the feet
        P = walk(t, stride=.24, lift=.14, bob=.06, lean=30, twist=9, sway=.05, head=(-20, 38, 0), wind=.2)
        for k in (-1, 1):
            y, z, _ = gait(t + (.5 if k > 0 else 0) + .06, .30, .22); P.arm[k] = dict(to=(k * .74 + P.root[0] * .3, .62 + y, .30 + z), pole=(k * 1.2, -.5, .3))
    else:
        L = key(t, [(0, 24), (.25, -6), (.36, -10), (.50, 46), (.68, 46), (.88, 28)]); hz = key(t, [(0, .9), (.25, 2.75), (.36, 2.85), (.50, .36), (.68, .36), (.88, .7)]); hy = key(t, [(0, .55), (.25, .05), (.36, -.05), (.50, .92), (.68, .92), (.88, .65)]); hx = key(t, [(0, .75), (.25, .52), (.36, .50), (.50, .42), (.68, .42), (.88, .7)])
        P = Pose(t=t, lean=L, wind=.25); P.root = (0, 0, key(t, [(0, -.03), (.3, .03), (.50, -.16), (.68, -.16), (.88, -.06)])); P.head = (-20, key(t, [(0, 32), (.3, 22), (.5, 50), (.68, 50), (.88, 36)]), 0)
        P.arm = {k: dict(to=(k * hx, hy, hz), pole=(k * 1.2, -.4, .4)) for k in (-1, 1)}; P.foot = {1: (.05, 0, 0), -1: (-.05, 0, 0)}
    r = Rig(P, hip=.86, hw=.21, torso=1.05, sw=.60, up=.62, fore=.64, ah=.12, neck=.16, foot_x=.27, toe=14)
    out = []
    tor = loft([(-.18, .27, .23, .25, 0, 0, 2.3), (.0, .36, .32, .30, 0, 0, 2.3), (.22, .41, .37, .30, 0, 0, 2.4), (.50, .52, .37, .34, 0, 0, 2.5), (.78, .62, .36, .40, 0, 0, 2.5), (.95, .56, .28, .38), (1.08, .34, .18, .28), (1.16, .16, .12, .16)], "pp_coat", nu=64, sub=6, group="torso")
    for k in (-1, 1): tor.bump((k * .22, .36, .80), (.20, .15, .13), (0, .06, 0)); tor.bump((k * .32, -.05, 1.02), (.18, .2, .14), (0, 0, .09))
    blend_xf(tor, r.pelvis, r.chest0, 0, .45); out.append(tor); out += head_primate(r.head @ T(0, .16, .10) @ S(1.42), t)
    base = r.pelvis
    def tail(u, v):
        a = u * 2.55; w = .37 + .30 * v ** 1.5 + .035 * v * np.sin(u * 9 + TAU * t); x = np.sin(a) * w; y = -np.cos(a) * w * .95 - .10 * v * (1 + .5 * np.sin(TAU * (t - v * .6))); return x, y, .10 - .74 * v
    out.append(sheet(tail, "pp_tail", 41, 15, group="tail", outer=(0, -1, 0)).xf(T(*P.root) @ T(0, 0, .84) @ R("x", -P.lean * .4)))
    for k in (-1, 1):
        Q = r.arm_path(k)
        out.append(limb(Q, [(0, .20), (.10, .25), (.3, .215), (.52, .20)], "c:coat", f"arm{k}", 0, .50, nu=28, cap1=.1)); out.append(limb(Q, [(.42, .15), (.6, .17), (1, .13)], "c:fur", f"fore{k}", .42, 1, nu=24))
        G = smooth_path([r.el[k] + (r.ha[k] - r.el[k]) * .16, r.ha[k] - (r.ha[k] - r.el[k]) * .04], 14, 0); out.append(tube(G, [(0, .235), (.5, .225), (1, .245)], "pp_gaunt", nu=32, group=f"gaunt{k}", cap0=.12, cap1=.12))
        d = norm(r.ha[k] - r.el[k]); q = norm(np.cross(d, (0, 0, 1)) * k + np.array([k * .5, 0, .8])); q = norm(q - np.dot(q, d) * d)   # tesla coil standing off the gauntlet
        c0 = r.el[k] + (r.ha[k] - r.el[k]) * .50 + q * .20; out.append(tube([c0, c0 + q * .20], [(0, .072), (1, .045)], "c:orange", nu=16, group=f"coil{k}", cap0=.1, cap1=.1)); out.append(ball(c0 + q * .27, .088, "m:brass", group=f"coilb{k}", nu=18, nv=11))
        out += arc(c0 + q * .30, r.ha[k] + q * .20 + d * .22, t, f"arc{k}", r=.017, amp=.07, seed=k + 5); out += arc(c0 + q * .32, c0 + q * .55 - d * .18, t, f"arc{k}", r=.013, amp=.05, n=5, seed=k + 9)
        out += fist(r.hand(k), .20, "c:furface", f"fist{k}", k=k, detail=True)
        out.append(limb(r.leg_path(k), [(0, .22), (.4, .19), (.6, .155), (1, .13)], "c:darkpurple", f"leg{k}", 0, 1, nu=24)); out += boot(r.footM[k], "c:furface", L=.40, W=.135, ah=.12, H=.12, group=f"foot{k}")
    for p in out: p.xf(S(1.55) @ T(0, 0 if pose else -.34, 0))        # contact point sits between knuckles and feet
    return out


# ================================================================= The Tin Tyrant
@mat("tt_torso", "purple", light=.86)
def _(P):
    x, y, z = P.x, P.y, P.z; f = y > 0; ax = np.abs(x)
    # furnace grin: glowing mouth in the belly with brass teeth
    m = np.where(f, np.maximum(ell(x, z, 0, .62, .36, .30), z - .60 - .55 * ax ** 1.6), 1)
    P.fill(np.where(f, m, 1) < .045, "brass"); P.ink(np.abs(m - .045) < P.lw * .7)
    P.fill(m < 0, "flame", True); P.fill(m < -.05, "flamein", True)
    P.ink((m < 0) & (np.abs(((x + .04) * 9) % 1 - .5) < .13)); P.ink((m < 0) & (np.abs(z - .47) < .020)); P.ink(np.abs(m) < P.lw * .8)
    for k in (-1, 1):                                       # deco sun rays
        for q in (.24, .36, .48): P.ink(~(m < .05) & f & (np.abs(ax - q - .20 * (z - .75)) < P.lw * .45) & (z > .70))
    P.fill(z < .14, "brass"); P.ink(np.abs(z - .14) < P.lw * .7)
    for i in range(16): a = TAU * i / 16; P.ink((np.abs(((np.arctan2(y, x) - a + math.pi) % TAU) - math.pi) * .35 < P.lw * 1.1) & (np.abs(z - .07) < P.lw * 1.1))
    b = ~f; P.ink(b & (np.abs(np.abs(((x * 7) % 1) - .5)) < P.lw * 3) & (z > .22) & (z < .92)); 

@mat("tt_head", "brass", vis=False, shade=-.05, light=.84)
def _(P):
    x, y, z = P.x, P.y, P.z; f = y > 0; ax = np.abs(x)
    for k in (-1, 1):
        d = np.where(f, poly(x, z, [(k * .018, .000), (k * .125, .062), (k * .135, .015), (k * .055, -.022)]), 1); P.fill(d < .012, "ink"); P.fill(d < 0, "red_glow", True); P.fill(np.where(f, ell(x, z, k * .078, .018, .020), 1) < 0, "flamein", True)
    P.ink(f & (ax < P.lw * .5) & (z > .05)); 
    mo = np.where(f, np.maximum(np.abs(z + .125 - .9 * ax ** 2 * 3) - .045, ax - .115), 1); P.fill(mo < 0, "flamein", True); P.ink(np.abs(mo) < P.lw * .7); P.ink((mo < 0) & (np.abs(((x + .0) * 24) % 1 - .5) < .14)); P.ink((mo < 0) & (np.abs(z + .125 - 2.7 * ax ** 2) < P.lw * .4))
    for k in (-1, 1): line(P, f, [(k * .06, -.06), (k * .14, -.09), (k * .15, -.17)], .9)
    P.fill(z > .115, "purple"); P.ink(np.abs(z - .115) < P.lw * .6)

@mat("tt_flute", "purple", light=.86)
def _(P): P.ink(np.abs(((P.x / TAU * 10) % 1) - .5) < .06)

@mat("tt_cape", "orange", shade=-.15, light=9)
def _(P):
    P.fill((np.abs(((P.x * 4.5) % 1) - .5) < .16) & (P.y < .88), "darkorange"); P.fill(P.y > .88, "brass"); P.ink(np.abs(P.y - .88) < P.lw * .4)

@mat("tt_skirt", "brass", light=.86)
def _(P): P.ink(np.abs(((P.x / TAU * 12) % 1) - .5) < .05); P.fill(P.y > .84, "purple"); P.ink(np.abs(P.y - .84) < .015)

def head_tyrant(M, t):
    out = [loft([(-.235, .085, .115, .06, 0, .02, 3.2), (-.19, .125, .145, .10, 0, .01, 3.4), (-.05, .165, .150, .15, 0, 0, 3.2), (.06, .175, .150, .16, 0, 0, 3.0), (.15, .155, .13, .15, 0, 0, 2.8), (.20, .09, .08, .09)], "tt_head", nu=56, sub=6, group="head")]
    out.append(tube([(0, .135, .055), (0, .175, -.045)], [(0, .014), (1, .034)], "m:brass", nu=12, group="nose", n=3))
    for i in range(7):                                       # crown of antennae, tallest in front
        a = math.radians(-105 + 35 * i); d = np.array([math.sin(a), math.cos(a)]); h = .30 - .10 * abs(i - 3) / 3; b = np.array([d[0] * .125, d[1] * .115, .165]); e = np.array([d[0] * .245, d[1] * .20, .165 + h])
        out.append(tube([b, e], [(0, .030), (.6, .018), (1, .010)], "m:brass", nu=12, group=f"cr{i}")); out.append(ball(e, .036, "f:lime" if (i + int(round(t * 8))) % 4 == 0 else "c:orange", group=f"crb{i}", nu=14, nv=9))
    out.append(tube([(.150 * math.sin(a), .140 * math.cos(a), .165) for a in np.linspace(0, TAU, 37)], .036, "m:brass", nu=12, group="crownring"))
    for k in (-1, 1): out.append(tube([(k * .15, 0, -.02), (k * .215, 0, -.02)], [(0, .075), (1, .055)], "c:purple", nu=18, group=f"ear{k}", cap1=.3)); out.append(tube([(k * .20, 0, -.02), (k * .27, 0, .16)], [(0, .018), (1, .010)], "m:brass", nu=8, group=f"earr{k}"))
    for p in out: p.xf(M)
    return out

def tyrant(clip, t, view, hi=False, pose=None):
    if pose: P = pose
    elif clip == "walk":
        P = walk(t, stride=.26, lift=.20, bob=.07, lean=3, swing=24, elbow=44, abduct=32, twist=9, sway=.06, head=(-16, 8, 0), wind=.18); P.chest_roll = -5 * sin(t)
    else:
        P = Pose(t=t, wind=.2); far = -1
        a = key(t, [(0, 40), (.28, 168), (.38, 172), (.52, 58), (.70, 58), (.88, 44)]); P.lean = key(t, [(0, 2), (.28, -9), (.38, -10), (.52, 20), (.70, 20), (.88, 6)]); P.chest_yaw = key(t, [(0, 0), (.30, 22), (.52, -24), (.70, -24), (.9, -4)])
        P.arm = {-1: (a, 22, key(t, [(0, 50), (.3, 40), (.52, 6), (.7, 6), (.9, 40)]), 0), 1: (key(t, [(0, 10), (.3, 30), (.52, -34), (.7, -34)]), 36, 60, 0)}
        P.root = (0, key(t, [(0, 0), (.3, -.05), (.52, .08), (.7, .08)]), key(t, [(0, -.03), (.3, .02), (.52, -.12), (.7, -.12)])); P.head = (-16, key(t, [(0, 6), (.3, 12), (.52, 22), (.7, 22)]), 0); P.foot = {-1: (.16, 0, 0), 1: (-.14, 0, 0)}
    r = Rig(P, hip=.92, hw=.20, torso=1.02, sw=.62, up=.46, fore=.46, ah=.14, neck=.27, foot_x=.24, toe=8)
    out = []
    tor = loft([(-.06, .32, .27, .27, 0, 0, 2.5), (.07, .38, .32, .30, 0, 0, 2.6), (.16, .37, .31, .29, 0, 0, 2.6), (.40, .46, .38, .33, 0, 0, 2.7), (.68, .56, .42, .36, 0, 0, 2.8), (.88, .56, .36, .35, 0, 0, 2.8), (1.02, .40, .25, .27, 0, 0, 2.6), (1.10, .20, .16, .17)], "tt_torso", nu=72, sub=6, group="torso"); blend_xf(tor, r.pelvis, r.chest0, -.05, .25); out.append(tor)
    out += head_tyrant(r.head @ S(1.45), t)
    out.append(tube([at(r.chest0, (0, 0, 1.04)), at(r.head, (0, 0, -.16))], .15, "c:iron", nu=20, group="neck"))
    out.append(tube([at(r.pelvis, (0, 0, .06)), at(r.pelvis, (0, 0, -.34))], [(0, .34), (1, .46)], "tt_skirt", nu=48, group="skirt", asp=.86, cap0=.05, cap1=.03))
    for k in (-1, 1):
        SM = r.chest0 @ T(k * .64, 0, .93) @ R("y", k * 14)   # stepped ziggurat pauldron
        for i, (z, rr, c) in enumerate(((-.02, .275, "m:brass"), (.075, .215, "c:purple"), (.16, .150, "m:brass"))): out.append(tube([(0, 0, z - .035), (0, 0, z + .045)], rr, c, nu=30, group=f"pau{k}{i}", cap0=.05, cap1=.12).xf(SM))
        out.append(tube([(0, 0, .20), (0, 0, .36)], [(0, .055), (1, .012)], "c:orange", nu=14, group=f"paus{k}").xf(SM))
        Q = r.arm_path(k, sm=1); out.append(limb(Q, .105, "c:iron", f"arm{k}", 0, .55, nu=20)); out.append(ball(r.el[k], .145, "m:brass", group=f"elb{k}", nu=20, nv=12))
        F = [r.el[k] + (r.ha[k] - r.el[k]) * .20, r.ha[k]]; out.append(tube(smooth_path(F, 12, 0), [(0, .145), (.8, .215), (1, .215)], "tt_flute", nu=30, group=f"fa{k}", cap0=.1, cap1=.08)); e = r.ha[k] - r.el[k]; out.append(tube([r.ha[k] - e * .10, r.ha[k] - e * .01], .236, "m:brass", nu=30, group=f"cuff{k}", cap0=.05, cap1=.08))
        out += fist(r.hand(k), .195, "m:brass", f"fist{k}", k=k, detail=True)
        L = r.leg_path(k, sm=1); out.append(limb(L, .115, "c:iron", f"leg{k}", 0, 1, nu=20)); out.append(ball(r.kn[k], .145, "m:brass", group=f"kn{k}", nu=20, nv=12)); out.append(tube(smooth_path([r.kn[k] + (r.ank[k] - r.kn[k]) * .25, r.ank[k]], 12, 0), [(0, .135), (1, .215)], "tt_flute", nu=30, group=f"shin{k}", cap0=.1, cap1=.1))
        for i, (z, w, l) in enumerate(((-.10, .46, .60), (-.02, .38, .48))): p = box((0, .06, z), (w, l, .10), "c:orange" if i else "c:brass", .2, group=f"foot{k}{i}").xf(r.footM[k]); p.V[:, 2] = np.maximum(p.V[:, 2], 0); out.append(p)
    out.append(cape(r, 1.60, .42, .82, "tt_cape", wind=P.wind, t=t, top=1.04, back=.44, amp=.06, folds=2.5))
    for p in out: p.xf(S(1.62))
    return out


# ================================================================= The Editor
@mat("ed_torso", "suit", light=.95)
def _(P):
    x, z = P.x, P.z; f = P.y > 0; ax = np.abs(x)
    w = .015 + .22 * np.clip((z - .42) / .55, 0, 1); v = f & (ax < w); P.fill(v, "pale"); P.ink(f & (np.abs(ax - w) < P.lw * .7))
    tie = np.where(f & (z > .38), poly(x, z, [(-.028, .93), (.028, .93), (.020, .88), (.052, .52), (0, .42), (-.052, .52), (-.020, .88)]), 1); P.fill(tie < 0, "purple"); P.ink(np.abs(tie) < P.lw * .7); P.ink((tie < 0) & (np.abs(z - .875) < P.lw * .5))
    for zz in (.12, .22, .32): d = np.where(f, np.hypot(x - .05, z - zz) - .018, 1); P.fill(d < 0, "orange", True)
    pk = f & (x > .10) & (x < .20) & (np.abs(z - .60) < .012); P.fill(pk, "lilac", True)
    for q, c in ((.125, "red"), (.155, "pencil"), (.18, "red")): P.fill(f & (np.abs(x - q) < .009) & (z > .60) & (z < .70), c, True)   # pens in the pocket

@mat("ed_sleeve", "pale", shade=.0)
def _(P):
    s = P.y; g = np.abs(s - .30) - .030; P.fill(g < 0, "orange"); P.ink(np.abs(g) < .008)
    P.fill((s > .90), "white"); P.ink(np.abs(s - .90) < .007); P.fill((s > .74) & stain(P.x * .9 + 3, (s - .9) * 11), "stain", True)

@mat("ed_glove", "suit", light=.95)
def _(P): P.fill(stain(P.x * 1.7 + 3, P.z * 1.7 + P.y), "stain", True)

def stain(x, y):
    """Blotchy splatter mask."""
    v = np.zeros(x.shape, bool); g = np.random.default_rng(5)
    for _ in range(16): v |= np.hypot(x - g.uniform(1, 5), y - g.uniform(-2, 2)) < g.uniform(.10, .38)
    return v

@mat("ed_head", "news", shade=.02, vis=False)
def _(P):
    x, y, z = P.x, P.y, P.z; f = y > 0; ax = np.abs(x)
    hair = (z > .085) & (y < .10) | ((y < -.015) & (z > -.10)) | ((ax > .085) & (y < .03) & (z > -.04)); P.fill(hair, "greyhair"); P.fill(hair & (z > .105) & (y > -.055), "news")
    # the eyeshade throws a hard black shadow; only the eyes burn through it
    sh = f & (z > -.018 + .030 * np.cos(x * 34)) & ~hair; P.ink(sh)
    for k in (-1, 1):
        white_eye(P, f, k * .049, .016, .037, .034, slant=17, cut=.0, col="orange", rim=0); d = np.where(f, ell(x, z, k * .049, .014, .024, .014), 1)
        P.fill(d < 0, "flamein", True); P.fill(f & (np.hypot(x - k * .047 - .004, z - .014) < .0075), "ink", True)
        line(P, f, [(k * .046, -.040), (k * .078, -.078), (k * .080, -.110)], 1.1)
        line(P, f, [(k * .088, -.030), (k * .070, -.120), (k * .050, -.165)], .8)
    grin(P, f, .006, -.112, .066, .036, skew=.30, curl=.62, lines=6, tooth="paper")
    line(P, f, [(-.02, -.190), (.004, -.196), (.028, -.188)], 1.0)

@mat("ed_hair", "news", shade=.02, light=.93)
def _(P):
    x, y, z = P.x, P.y, P.z                                  # bald crown, grey fringe, a few combed-over strands
    P.fill((y < -.055) & (z < .150), "greyhair"); P.ink(np.abs(y + .055) + 9 * np.clip(z - .150, 0, 1) < P.lw * .4)
    for q in (-.052, -.020, .012, .044): P.ink((np.abs(x - q - .10 * (y + .05) - .02 * np.sin(y * 20)) < P.lw * .55) & (y > -.09))

@mat("ed_visor", "green", shade=-.3, vis=False, light=.80)
def _(P):
    P.fill(np.abs(P.x + .45 - P.y * .3) < .10, "lime", True); P.fill(np.abs(P.x + .22 - P.y * .3) < .035, "lime", True)

@mat("ed_tail", "suit", shade=.0, light=.95)
def _(P):
    P.fill(P.back, "purple")

@mat("ed_pencil", "pencil", light=.82)
def _(P):
    s, a = P.y, P.x
    P.ink(np.abs(((a / TAU * 6) % 1) - .5) < .035)
    P.fill(s < .055, "eraser"); P.fill((s >= .055) & (s < .115), "steel"); P.ink((np.abs(((s - .055) / .02) % 1 - .5) < .15) & (s > .055) & (s < .115)); P.ink(np.abs(s - .055) < .004); P.ink(np.abs(s - .115) < .004)
    cone = .845 + .018 * np.cos(a * 6); P.fill(s > cone, "wood"); P.ink(np.abs(s - cone) < .004); P.fill(s > .95, "pencil")
    P.fill((s > .20) & (s < .26), "lilac"); P.ink(np.abs(np.abs(s - .23) - .03) < .003)

@mat("ed_eraser", "eraser", light=.90)
def _(P):
    x, y, z = P.x, P.y, P.z; P.fill(z < -.02, "pencil"); P.ink(np.abs(z + .02) < P.lw * .7); P.fill(np.abs(z + .11) < .022, "white")
    P.fill((z > -.02) & stain(x * 7 + 3, z * 7 + y * 3), "stain", True)

def head_editor(M, t):
    out = [loft([(-.225, .022, .050, .02, 0, .045, 2.2), (-.195, .046, .074, .04, 0, .032, 2.3), (-.12, .078, .088, .07, 0, .018, 2.3), (-.03, .102, .098, .11, 0, .008, 2.3), (.06, .108, .100, .125), (.13, .098, .085, .118), (.175, .06, .05, .07)], "ed_head", nu=56, sub=6, group="head")]
    for k in (-1, 1): out[0].bump((k * .070, .08, -.035), (.030, .04, .022), (k * .012, .014, 0))
    out[0].bump((0, .10, -.205), (.03, .04, .03), (0, .022, -.012))
    out.append(loft([(-.052, .012, .040, .01, 0, .012), (-.034, .019, .046, .01, 0, .006), (.0, .014, .026, .01), (.035, .009, .010, .01)], "c:news", nu=14, sub=3, group="nose").xf(T(0, .098, 0)))
    for k in (-1, 1): out.append(ball((k * .108, -.012, -.012), (.018, .030, .048), "c:news", group=f"ear{k}", nu=12, nv=8))
    # slicked hair, widow's peak
    out.append(loft([(.05, .112, .02, .130, 0, -.012), (.10, .114, .070, .134, 0, -.008), (.145, .100, .072, .120, 0, -.014), (.176, .062, .045, .08, 0, -.024)], "ed_hair", nu=36, sub=4, group="head"))
    # green eyeshade: headband plus a big sloping bill
    out.append(tube([(.118 * math.sin(a), .118 * math.cos(a) - .006, .084 + .006 * math.cos(a)) for a in np.linspace(0, TAU, 41)], .017, "c:darkgreen", nu=10, group="band"))
    def bill(u, v): a = u * 1.25; rr = .118 + .155 * v * np.cos(u * 1.35); return np.sin(a) * rr, np.cos(a) * rr - .004, .088 + .004 * v
    p = sheet(bill, "ed_visor", 33, 9, group="visor", outer=(0, 0, 1)); out.append(p)
    for q in out: q.xf(M)
    return out

def pencil(M, L=3.15, r=.085):
    s = np.linspace(0, 1, 90); Q = np.stack([s * 0, s * 0, s * L], -1)
    return [tube(Q, [(0, r * .96), (.055, r * .96), (.056, r * 1.05), (.115, r * 1.05), (.116, r), (.82, r), (.99, r * .10), (1, r * .05)], "ed_pencil", nu=24, group="pencil", n=2.4, cap0=.5, cap1=.4).xf(M)]

def editor(clip, t, view, hi=False, pose=None):
    grip = 1.5; far = 1 if view == "back" else -1
    if pose: P = pose; pd = P.pencil; grip = getattr(P, "grip", grip)
    elif clip == "walk":
        P = walk(t, stride=.38, lift=.18, bob=.06, lean=9, twist=8, sway=.03, head=(-20, 21, 0), wind=.3)
        P.arm[far] = dict(to=(far * .60, .34 + .04 * cos(t), .62 + .03 * sin(2 * t)), pole=(far, -.6, -.3), local=True); P.arm[-far] = (-6 - 20 * (cos(t) if far < 0 else -cos(t)), 26, 58, 0); pd = np.array([-far * .02, .40, 1.0 + .05 * sin(t)])
    else:                                                    # wind up behind the head, then a sweeping red-line slash
        P = Pose(t=t, wind=.35)
        P.lean = key(t, [(0, 4), (.28, -8), (.38, -10), (.52, 26), (.68, 26), (.88, 10)]); P.chest_yaw = key(t, [(0, 0), (.30, 26), (.52, -26), (.68, -30), (.9, -6)]); P.head = (-18, key(t, [(0, 12), (.3, 14), (.52, 28), (.68, 28), (.9, 16)]), 0)
        P.root = (0, key(t, [(0, 0), (.3, -.08), (.52, .12), (.68, .12)]), key(t, [(0, -.04), (.3, 0), (.52, -.20), (.68, -.20), (.9, -.08)])); P.foot = {-1: (.30, 0, 0), 1: (-.26, 0, -14)}
        h = key(t, [(0, (-.55, .40, .75)), (.28, (-.50, .02, .98)), (.38, (-.50, -.02, 1.00)), (.52, (-.20, .66, .56)), (.68, (-.16, .64, .50)), (.88, (-.5, .45, .7))]); P.arm[-1] = dict(to=h, pole=(-1, -.6, -.3), local=True); P.arm[1] = (key(t, [(0, 0), (.3, 40), (.52, -40), (.68, -40)]), 34, 50, 0)
        grip = key(t, [(0, 1.5), (.26, 2.2), (.40, 2.2), (.52, 1.5)])
        a = math.radians(key(t, [(0, 60), (.28, 116), (.38, 119), (.52, 4), (.68, -2), (.88, 40)])); pd = np.array([0.0, math.cos(a), math.sin(a)])
    r = Rig(P, hip=1.42, hw=.135, torso=.92, sw=.36, up=.56, fore=.54, ah=.10, neck=.33, foot_x=.14, toe=12)
    out = []
    tor = loft([(-.10, .165, .14, .15), (.02, .185, .15, .15), (.20, .150, .125, .12), (.45, .215, .165, .15, 0, 0, 2.3), (.70, .305, .185, .18, 0, 0, 2.5), (.85, .315, .15, .17, 0, 0, 2.4), (.95, .18, .10, .13, 0, -.01), (1.02, .075, .075, .08, 0, .01), (1.14, .062, .062, .065, 0, .04)], "ed_torso", nu=60, sub=6, group="torso"); blend_xf(tor, r.pelvis, r.chest0, .0, .35); out.append(tor)
    out.append(tube([at(r.chest0, (0, .012, .98)), at(r.head, (0, 0, -.10))], .066, "c:news", nu=16, group="neck")); out += head_editor(r.head @ S(1.80 if hi else 1.70), t)
    for k in (-1, 1):                                        # stiff wing collar
        out.append(slab([(0, 0), (.13, .02), (.10, .13), (.02, .16)], .02, "c:white", group=f"collar{k}").xf(r.chest0 @ T(k * .02, .12, .93) @ R("z", k * -28) @ S(k, 1, 1)))
    for k in (-1, 1):                                        # tailcoat tails
        def tail(u, v, k=k): x = k * (.10 + .085 * u + .10 * v) ; y = -.13 - .04 * (1 - u * u) - (.10 + .75 * P.wind) * v ** 1.2 - .06 * v * np.sin(TAU * (t + .12 * k - v * .7)); return x * (1 - .25 * v * (np.abs(u) > 2)), y, .04 - 1.15 * v * (1 - .10 * u * k) + .03 * v * np.cos(TAU * (t - v))
        q = sheet(tail, "ed_tail", 13, 25, group=f"tail{k}", outer=(0, -1, 0)); q.xf(T(*P.root) @ T(0, 0, 1.44) @ R("z", P.hip_yaw)); out.append(q)
        Q = r.arm_path(k); out.append(limb(Q, [(0, .098), (.08, .120), (.24, .098), (.30, .086), (.36, .100), (.50, .080), (.62, .088), (.92, .066), (1, .078)], "ed_sleeve", f"arm{k}", 0, 1, nu=26, cap1=.2))
        H = r.hand(k)
        if k != far or clip == "attack" and k == 1:
            E = H @ T(0, 0, .17); out.append(box((0, 0, .10), (.26, .30, .46), "ed_eraser", .16, group="eraser").xf(E @ R("x", 90) @ S(1.25)))
            for i in range(4): out.append(tube(spline_path([(-k * .02, (.105 - i * .07), .06), (k * .0, (.12 - i * .075), .20), (-k * .05, (.12 - i * .075), .30)], 10), [(0, .034), (1, .022)], "ed_glove", nu=10, group=f"fg{k}{i}").xf(H @ T(k * .17, 0, -.02)))
            out.append(ball((0, 0, .05), (.075, .11, .09), "ed_glove", group=f"hand{k}", n=2.4, nu=20, nv=12).xf(H))
        else:
            out += fist(H, .115, "ed_glove", f"fist{k}", k=k, detail=True); c = at(H, (-k * .03, 0, .10)); d = norm(pd); out += pencil(frame(c - d * grip, d))
        L = r.leg_path(k); out.append(limb(L, [(0, .140), (.25, .118), (.5, .085), (.8, .078), (1, .085)], "c:suit", f"leg{k}", 0, .99, nu=22)); out += boot(r.footM[k], "c:ink", L=.42, W=.082, ah=.10, H=.08, group=f"foot{k}", toe=.85)
    for p in out: p.xf(S(1.72))
    return out

CHARS = {"primate": primate, "tyrant": tyrant, "editor": editor}
