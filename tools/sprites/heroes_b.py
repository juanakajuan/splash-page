"""Lady Ampere, The Night Moth, Gran Granite, the sidekick and the civilian."""
from rig import *
from ink import *
from faces import *
from geo import _skin_rings as skin_rings

def zigzag(y, amp, n, ph=0.0):
    """Triangle wave used for bolt piping."""
    q = (y * n + ph) % 1; return amp * (4 * np.abs(q - .5) - 1)

# ================================================================= Lady Ampere
BOLT = np.array([(.035, .155), (-.045, .02), (-.005, .02), (-.03, -.14), (.055, .035), (.012, .035), (.06, .155)])

@mat("am_torso", "cyan")
def _(P):
    x, z = P.x, P.z; f = P.y > 0; ax = np.abs(x)
    side = ax > np.interp(z, [0, .2, .45, .6], [.10, .085, .15, .07]); P.fill(side & (z < .50), "white"); 
    P.ink((np.abs(ax - np.interp(z, [0, .2, .45, .6], [.10, .085, .15, .07])) < P.lw * .5) & (z < .50))
    d = np.where(f, poly(x, z, BOLT * 1.12 + (0, .37)), 1); P.fill(d < 0, "yellow", True); P.ink(np.abs(d) < P.lw * .75)
    P.fill(z > .555, "white"); P.ink(np.abs(z - .555) < P.lw * .6)
    P.fill(z < .055, "yellow"); P.ink(np.abs(z - .055) < P.lw * .6); P.fill(z < .0, "cyan"); P.ink(np.abs(z) < P.lw * .6)

@mat("am_limb", "white")
def _(P):
    a, s = P.x, P.y; q = np.abs(a - zigzag(s, .42, 5))
    P.fill(q < .42, "yellow"); P.ink(np.abs(q - .42) < P.lw * 4)

@mat("am_leg", "cyan")
def _(P):
    a, s = P.x, P.y
    for c in (-1.2, 1.6):
        q = np.abs(a - c - zigzag(s, .34, 5)); P.fill(q < .32, "yellow"); P.ink(np.abs(q - .32) < P.lw * 4)

@mat("am_glove", "cyan")
def _(P): P.fill(P.y < .67, "yellow"); P.ink(np.abs(P.y - .67) < P.lw * 1.4)

@mat("am_boot", "white")
def _(P): P.fill(P.y < .56, "yellow"); P.ink(np.abs(P.y - .56) < P.lw * 1.4)

@mat("am_hair", "yellow", shade=-9, vis=False, light=9)
def _(P):
    P.fill(P.y < .16, "amber"); P.fill((P.x > .25) & (P.y < .80), "amber"); P.fill((np.abs(P.x + .45) < .16) & (P.y > .22) & (P.y < .66), "glow")

@mat("am_head", "skin", shade=-.12, vis=False)
def _(P):
    x, y, z = P.x, P.y, P.z; f = y > 0
    P.fill((z > .135) | (y < -.03), "yellow")
    # cyan visor band sweeping back to the ears
    top, bot = .085 + .10 * np.abs(x), -.002 + .18 * np.abs(x)
    mk = (y > -.03) & (z < top) & (z > bot); P.fill(mk, "cyan"); P.ink((y > -.03) & ((np.abs(z - top) < P.lw * .4) | (np.abs(z - bot) < P.lw * .4)))
    for k in (-1, 1): white_eye(P, f, k * .058, .048, .040, .040, slant=16, cut=.05)
    for k in (-1, 1): brow(P, f, k * .058, .112, .040, 12, .013)
    for k in (-1, 1): P.fill(f & (np.hypot(np.abs(x) - .070, z + .045) < .016), "blush", True)
    d = grin(P, f, .012, -.082, .036, .020, skew=.4, curl=.4)
    P.fill(f & (ell(x, z, .012, -.106, .026, .010) < 0), "red", True); P.fill(f & (np.abs(z + .078 - .3 * (x - .012) ** 2 * 10) < .006) & (np.abs(x - .012) < .038), "red", True)

SPIKES = [  # base (y, z), direction of travel, length, width, x offset
    ((.07, .11), (-.45, 1.0), .24, .070, .03), ((.02, .13), (-1.0, .50), .44, .095, -.02), ((-.05, .11), (-1.0, .10), .58, .100, .03),
    ((-.09, .05), (-1.0, -.20), .50, .095, -.02), ((-.10, -.03), (-1.0, -.55), .34, .080, .02)]

# One lightning lock as (across, along) pairs up its left and right edges: a barb on each side, then the point.
LOCK = np.array([((-.90, 0), (.90, 0)), ((-.52, .47), (1.12, .36)), ((-.52, .50), (.52, .44)), ((-.92, .62), (.34, .66)), ((.02, .99), (.10, 1.0))])

def bolt_spike(b, d, L, w, x, wob=0.0, fan=None):
    """One jagged lock; fan gives a full 3D direction whose flat side faces forward, else it lies in the profile plane."""
    b = np.array([x, b[0], b[1]])
    if fan is None: d = norm((0, d[0], d[1])); q = np.array([0, -d[2], d[1]])
    else: d = norm(fan); q = norm(np.cross(d, (0, 1, 0)))
    P = LOCK.reshape(-1, 2); N = np.cross(q, d) * (.0375 if fan is None else .0225)
    V = (b + d * (P[:, 1:] * L) + q * (P[:, :1] * w + wob * L * P[:, 1:] ** 2)).reshape(-1, 2, 3)
    rings = np.stack([V[:, 0] - N, V[:, 1] - N, V[:, 1] + N, V[:, 0] + N], 1); C = np.c_[P, np.zeros(len(P))].reshape(-1, 2, 3)
    V, F = skin_rings(rings)
    return Part(V, F, np.vstack([C[:, [0, 1, 1, 0]].reshape(-1, 3), [0, 0, 0], [0, 1, 0]]), mat="am_hair", group=f"spike{b[0]:.2f}{b[1]:.2f}{b[2]:.2f}", flat=True)

def head_ampere(M, t=0.0, hi=False):
    out = [loft([(-.165, .030, .050, .02, 0, .045), (-.14, .062, .085, .04, 0, .025, 2.2), (-.07, .100, .098, .09, 0, .01, 2.2), (.02, .118, .105, .125), (.10, .115, .098, .125), (.165, .08, .07, .09)], "am_head", nu=48, sub=5, group="head")]
    out.append(loft([(-.030, .014, .018, .01, 0, .0), (-.012, .017, .024, .01), (.03, .009, .010, .01)], "c:skin", nu=12, sub=2, group="nose").xf(T(0, .100, -.01)))
    out.append(ball((0, -.045, .085), (.132, .135, .110), "c:yellow", group="hair"))
    for k in (-1, 1): out.append(ball((k * .118, -.015, .03), (.026, .036, .036), "c:white", group=f"disc{k}", nu=14, nv=8))
    if hi:                                                # posters face the viewer: the mane fans out like a corona
        for i, (a, L) in enumerate(((-104, .30), (-74, .42), (-44, .50), (-14, .56), (16, .50), (46, .44), (76, .34))):
            r_ = math.radians(a + 5 * sin(t + i * .2)); d = np.array([math.sin(r_), -.35, math.cos(r_)])
            out.append(bolt_spike((-.030 - .055 * (i % 2) - .006 * i, .075 + .055 * d[2]), None, L, .092, .085 * d[0], fan=d))
        out.append(bolt_spike((.085, .150), None, .26, .060, -.045, fan=(-.55, .25, 1.0))); out.append(bolt_spike((.135, .145), None, .22, .055, .045, fan=(.75, .25, .9)))
    else:
        for i, s in enumerate(SPIKES): out.append(bolt_spike(*s, wob=.07 * sin(t + i * .23)))
        for k in (-1, 1):                                 # side locks break the profile up
            for i, s in enumerate(SPIKES[1:4]): out.append(bolt_spike(s[0], (s[1][0] * 1.1, s[1][1] * .8), s[2] * .8, s[3] * .8, k * .07, wob=.05 * sin(t + i * .4 + .2)))
    for p in out: p.xf(M)
    return out

def crackle(c, r, f, group, cols=("f:spark", "f:yellow")):
    """Star-shaped spark burst of thin bolts radiating from a point; jumps every frame."""
    g = np.random.default_rng(int(f * 8) % 8 * 7 + 3); out = []
    for i in range(5):
        a = TAU * (i + g.random() * .7) / 5; d = np.array([math.cos(a), g.uniform(-.4, .4), math.sin(a)]); L = r * g.uniform(1.4, 2.3)
        q = np.array([-d[2], 0, d[0]]); pts = [c + d * r * .8, c + d * L * .72 + q * r * .30, c + d * L * .78 - q * r * .22, c + d * L * 1.25]
        Q = np.array([np.asarray(pts[j]) * (1 - e) + np.asarray(pts[j + 1]) * e for j in range(3) for e in (0.02, .98)])
        out.append(tube(Q, [(0, r * .30), (.5, r * .25), (1, .004)], cols[i % len(cols)], nu=8, group=group))
    return out

def ampere(clip, t, view, hi=False, pose=None):
    if clip == "dash" and not pose:                       # a flying lunge: one knee drives through, everything else trails
        q = surge(t); P = Pose(t=t); P.lean = 58 * q; P.root = (0, -.10 * q, .06 * q); P.head = (-16 * view.side, 8, 0)
        P.arm = {k: (14 - 92 * q, 34 - 8 * q, 60 - 48 * q, 5) for k in (-1, 1)}
        P.foot = {1: (.50 * q, .42 * q, -8 * q), -1: (-.82 * q, .42 * q, -84 * q)}
    else: P = pose or (walk(t, stride=.34, lift=.20, bob=.05, lean=9, swing=44, elbow=78, abduct=16, twist=13, head=(-16 * view.side, 10, 0)) if clip == "walk" else
                 idle(t, arm=(14, 34, 96, 10), splay=.09, breathe=.022, head=(-16 * view.side, 10, 0)))
    r = Rig(P, hip=1.02, hw=.105, torso=.60, sw=.225, up=.29, fore=.27, ah=.09, neck=.25)
    out = []
    tor = loft([(-.13, .115, .10, .13), (-.04, .168, .115, .155), (.05, .158, .11, .13), (.17, .108, .09, .09), (.30, .145, .115, .10), (.42, .185, .135, .115), (.53, .185, .10, .11), (.59, .105, .07, .085), (.66, .052, .055, .055, 0, .01), (.76, .05, .05, .05, 0, .02)],
               "am_torso", nu=52, sub=6, group="torso")
    for k in (-1, 1): tor.bump((k * .075, .13, .405), (.07, .07, .06), (0, .045, 0))
    blend_xf(tor, r.pelvis, r.chest0, .0, .2); out.append(tor); out += head_ampere(r.head @ S(1.32), t, hi)
    for k in (-1, 1):
        Q = r.arm_path(k)
        out.append(limb(Q, [(0, .062), (.1, .082), (.3, .066), (.48, .054), (.62, .064), (1, .045)], "am_limb", f"arm{k}", 0, .72, nu=24))
        out.append(limb(Q, [(.6, .094), (.67, .090), (.9, .060), (1, .058)], "am_glove", f"cuff{k}", .60, 1, nu=22, cap0=.15))
        H = r.hand(k); out += fist(H, .088, "c:cyan", f"fist{k}", k=k, detail=True)
        if clip == "dash" and not pose: out += crackle(r.ank[k], .10, t + .4 * (k > 0), f"heel{k}")
        out += crackle(at(H, (0, 0, .075)), .085 if hi else (.17 if clip == "dash" else .11), t + .25 * (k > 0), f"spark{k}")
        Q = r.leg_path(k)
        out.append(limb(Q, [(0, .128), (.15, .132), (.42, .090), (.52, .074), (.64, .088), (1, .05)], "am_leg", f"leg{k}", 0, .75, nu=26))
        out.append(limb(Q, [(.5, .105), (.56, .106), (.66, .100), (.9, .062), (1, .066)], "am_boot", f"boot{k}", .5, 1, nu=24, cap0=.15))
        out += boot(r.footM[k], "c:white", L=.30, W=.072, ah=.09, H=.075, group=f"foot{k}")
    return out


# ================================================================= The Night Moth
def moth_hem(u): return -.15 + .15 * np.abs(np.sin(u * math.pi * 2.0)) ** .55 + .08 * np.abs(u)

@mat("mo_wing", "cream", shade=-.15, light=9)
def _(P):
    u, v = P.x, P.y; a = np.abs(u); v0 = v
    v = v * (1 + moth_hem(u)) / .93                         # pattern ignores the scallops, only the border follows them
    P.fill(v < .14, "rust"); P.ink(np.abs(v - .14) < P.lw * .45)
    w = np.abs(v - .30 - .04 * np.cos(a * 9)); P.fill(w < .022, "rust")
    e = .5; cx, cz = .56, .60
    for rr, c, k in ((.30, "rust", 1), (.225, "yellow", 1), (.155, "hairblack", 1), (.055, "white", 0)):
        d = ell(a, v * 1.25, cx - (0 if k else .05), cz * 1.25 - (0 if k else .05), rr, rr * 1.0); P.fill(d < 0, c, c == "white"); 
        if k: P.ink(np.abs(d) < P.lw * .40)
    P.fill(v0 > .90, "rust"); P.ink(np.abs(v0 - .90) < P.lw * .45)
    P.ink(a < P.lw * .3)

@mat("mo_torso", "rust")
def _(P):
    x, z = P.x, P.z; f = P.y > 0; ax = np.abs(x)
    v = f & (ax < .13 * np.clip((z - .22) / .32, 0, 1)); P.fill(v, "cream"); P.ink(f & (np.abs(ax - .13 * np.clip((z - .22) / .32, 0, 1)) < P.lw * .6) & (z > .20))
    P.ink(f & (ax < P.lw * .4) & (z < .24) & (z > .05))
    for zz in (.13, .19): P.ink(f & (np.hypot(ax - .035, z - zz) < P.lw * .9))
    P.fill(z < .055, "brown"); P.ink(np.abs(z - .055) < P.lw * .6); P.fill(z < -.005, "rust"); P.ink(np.abs(z + .005) < P.lw * .6)
    b = np.where(f, np.maximum(ax - .035, np.abs(z - .025) - .030), 1); P.fill(b < 0, "gold"); P.ink(np.abs(b) < P.lw * .6)

@mat("mo_head", "cream", shade=-.1, vis=False)
def _(P):
    x, y, z = P.x, P.y, P.z; f = y > 0
    face = f & (z < -.045) & (np.abs(x) < .085); P.fill(face, "skin"); P.ink(f & (np.abs(z + .045) < P.lw * .5) & (np.abs(x) < .085)); P.ink(f & (np.abs(np.abs(x) - .085) < P.lw * .5) & (z < -.045))
    P.fill(np.abs(x) < .022 * (z > .0), "rust"); 
    line(P, f, [(-.030, -.098), (.0, -.103), (.040, -.092)], 1.3)

@mat("mo_goggle", "yellow", shade=-9, vis=False, light=9)
def _(P):
    P.fill((ell(P.x, P.z, -.35, .35, .30, .20, 40) < 0), "white", True)

@mat("mo_ant", "cream", shade=-.4, light=9)
def _(P):
    P.ink(np.abs(P.x) < .13); q = ((P.y * 13 + np.abs(P.x) * .55) % 1); P.ink(q < .30)

@mat("mo_fur", "cream", shade=.0)
def _(P): pass

def head_moth(M, t=0.0):
    out = [loft([(-.175, .042, .062, .03, 0, .035, 2.4), (-.15, .075, .092, .05, 0, .02, 2.5), (-.07, .108, .104, .10, 0, .01, 2.3), (.02, .124, .110, .130), (.10, .118, .10, .125), (.17, .075, .06, .08)], "mo_head", nu=48, sub=5, group="head")]
    out.append(ball((0, .118, -.045), (.018, .024, .026), "c:cream", group="nose", nu=12, nv=8))
    for k in (-1, 1):
        G = T(k * .062, .092, .035) @ R("z", -k * 20) @ R("x", 6)
        out.append(tube([(0, -.02, 0), (0, .040, 0)], .070, "c:brown", nu=26, group=f"gog{k}", cap0=.1, cap1=.12).xf(G))
        out.append(ball((0, .043, 0), (.055, .020, .055), "mo_goggle", group=f"lens{k}", nu=26, nv=12).xf(G))
        sw = .05 * sin(t + .1 * k)
        Q = spline_path([(k * .05, .05, .13), (k * .13, .10, .29), (k * .28, .04 - sw, .42), (k * .43, -.09 - 2 * sw, .43)], 26)
        out.append(ribbon(Q, [(0, .012), (.12, .028), (.45, .078), (.8, .056), (1, .006)], .022, "mo_ant", side=(k * .55, -.2, -1), group=f"ant{k}"))
    out.append(tube(spline_path([(-.125, -.02, .035), (0, -.135, .04), (.125, -.02, .035)], 16), .018, "c:brown", nu=10, group="strap"))
    for p in out: p.xf(M)
    return out

def ruff(M, r, n, size, mat, squash=.8, front=0.03, group="ruff", seed=1):
    out = []
    for i in range(n):
        a = TAU * i / n; g = 1 + .15 * math.sin(i * 2.4)
        out.append(ball((r * math.sin(a), r * squash * math.cos(a) + front, .012 * math.cos(i * 1.7)), size * g, mat, group=group, nu=14, nv=9).xf(M))
    return out

def moth_wings(r, t, glide=0.0, L=1.22, span=1.12, top=.66, back=.15):
    """Two wings hinged along the spine. One beat per loop: spread wide, then swept together behind the back, tips trailing.
    glide 1 holds them out flat with the tips raked back."""
    def fn(u, v):
        ve = v * (1 + moth_hem(u)); a = np.abs(u)
        s = a * (.22 + (span - .22) * np.sin(np.clip(ve, 0, 1.2) * math.pi / 2) ** .8)
        phi = np.radians((27 - 37 * np.cos(TAU * (t - .13 * a - .05 * ve))) * (1 - glide) + glide * (4 + 5 * np.sin(TAU * (2 * t - .3 * a))))
        x = np.sign(u) * s * np.cos(phi)
        y = -back - s * np.sin(phi) - .16 * ve + .07 * np.sin(math.pi * a) * ve
        z = top - L * ve + (.42 - .50 * glide) * s
        return x, y, z
    return sheet(fn, "mo_wing", 81, 33, group="cape").xf(r.chest0)

def moth(clip, t, view, hi=False, pose=None):
    if pose: P = pose
    elif clip == "dash":                                  # a glider: flat, arms back, wings spread and raked
        P = dash(t, 84, (-16 * view.side, 10, 0), 1.00, .09, shift=.12); q = surge(t)
        P.arm = {k: (8 - 26 * q, 44 - 14 * q, 44 - 34 * q, 5) for k in (-1, 1)}
    else:
        P = hover(t, head=(-16 * view.side, 10, 0), bob=.05)
        P.arm = {k: (8 + 4 * sin(t), 44, 44, 5) for k in (-1, 1)}
    r = Rig(P, hip=1.00, hw=.105, torso=.60, sw=.26, up=.29, fore=.28, ah=.09, neck=.25)
    out = []
    tor = loft([(-.13, .115, .10, .12), (-.04, .155, .115, .135), (.05, .150, .11, .12), (.17, .142, .105, .10), (.32, .185, .135, .12), (.45, .220, .145, .13), (.54, .205, .11, .12), (.60, .11, .08, .09), (.68, .06, .06, .06), (.76, .06, .06, .06)], "mo_torso", nu=48, sub=5, group="torso")
    blend_xf(tor, r.pelvis, r.chest0, .0, .2); out.append(tor); out += head_moth(r.head @ S(1.2), t)
    out += ruff(r.chest0 @ T(0, -.01, .60) @ R("x", -10), .165, 13, .068, "mo_fur")
    for k in (-1, 1):
        Q = r.arm_path(k)
        out.append(limb(Q, [(0, .070), (.1, .090), (.3, .072), (.5, .058), (.62, .068), (1, .05)], "c:rust", f"arm{k}", 0, .74, nu=22))
        out.append(limb(Q, [(.58, .092), (.7, .082), (1, .058)], "c:cream", f"cuff{k}", .60, 1, nu=20, cap0=.2))
        out += fist(r.hand(k), .085, "c:cream", f"fist{k}", k=k, detail=True)
        Q = r.leg_path(k)
        out.append(limb(Q, [(0, .112), (.15, .118), (.42, .086), (.52, .074), (.64, .086), (1, .05)], "c:rust", f"leg{k}", 0, .75, nu=22))
        out.append(limb(Q, [(.52, .100), (.6, .096), (.9, .064), (1, .068)], "c:cream", f"boot{k}", .53, 1, nu=20, cap0=.2))
        out += boot(r.footM[k], "c:cream", L=.30, W=.074, ah=.09, H=.075, group=f"foot{k}")
    if not pose:
        out.append(moth_wings(r, t, surge(t) if clip == "dash" else 0.0)); return out
    flap = .10 * sin(t)
    out.append(cape(r, 1.28, .27, view.mix(.80, 1.02) + flap, "mo_wing", wind=P.wind, t=t, top=.63, back=.17, amp=.045, folds=2, hem=moth_hem, drop=getattr(P, "wing", 1.0), nu=81, curl=view.mix(-.1, .9), twist=view.mix(.55, 0) * view.side))
    return out


# ================================================================= Gran Granite
@mat("gg_head", "stone", shade=.05, vis=False)
def _(P):
    x, y, z = P.x, P.y, P.z; f = y > 0
    for k in (-1, 1):
        d = np.where(f, ell(x, z, k * .080, .012, .062, .062), 1); P.fill(d < 0, "white", True)
        P.fill(np.where(f, ell(x, z, k * .078 + .016, .010, .024, .028), 1) < 0, "ink", True); P.fill(np.where(f, ell(x, z, k * .078 + .008, .020, .009), 1) < 0, "white", True)
        P.fill(np.abs(d) < P.lw * .55, "red", True); P.ink(np.abs(d - P.lw * .75) < P.lw * .25)
        brow(P, f, k * .070, .098, .045, 14, .022, col="stonehair")
        line(P, f, [(k * .075, -.075), (k * .105, -.10), (k * .10, -.14)], .8)
    P.fill(f & (np.abs(z - .018) < P.lw * .5) & (np.abs(x) < .016), "red", True)
    grin(P, f, .0, -.092, .064, .040, skew=.1, curl=.6)
    P.ink((np.abs(z - .13 - .02 * np.sin(x * 30)) < P.lw * .3) & (y < 0))

@mat("gg_body", "gold")
def _(P):
    x, z = P.x, P.z; f = P.y > 0; ax = np.abs(x)
    v = f & (ax < .025 + .26 * np.clip(z - .28, 0, 1)); P.fill(v, "white"); P.ink(f & (np.abs(ax - .025 - .26 * np.clip(z - .28, 0, 1)) < P.lw * .6))
    for zz in (.08, .17, .26): d = np.where(f, np.hypot(x + .055, z - zz) - .018, 1); P.fill(d < 0, "red"); P.ink(np.abs(d) < P.lw * .45)
    P.fill(z < .025, "white"); P.ink(np.abs(z - .025) < P.lw * .6)

@mat("gg_skirt", "cyan")
def _(P):
    P.fill(dots(P.x / 3.0, P.y * .9, .24, .30), "white"); P.fill(P.y > .86, "white"); P.ink(np.abs(P.y - .86) < P.lw * 1.5)

@mat("gg_fist", "stone", shade=.12)
def _(P):
    for pts in ([(-.7, .1), (-.2, .3), (.1, .1), (.5, .5)], [(.1, .1), (.2, -.4), (-.1, -.7)]):
        P.ink((P.y > 0) & stroke(P.x, P.z, pts, P.lw * 1.0, smooth=False)); P.ink((P.y < 0) & stroke(P.x, P.z, pts, P.lw * 1.0, smooth=False))

@mat("gg_sleeve", "gold")
def _(P): P.fill(P.y > .84, "white"); P.ink(np.abs(P.y - .84) < P.lw * 2)

def head_granite(M):
    h = rock((0, 0, 0), .19, "gg_head", seed=4, n=70, group="head", squash=(.95, .88, 1.0)); h.C = h.V.copy(); h.scale = 1.0; h.xf(S(1.12))
    out = [h, rock((0, .175, -.035), .038, "c:stone", seed=2, n=20, group="nose")]
    out.append(rock((0, -.045, .085), .185, "c:stonehair", seed=7, n=50, group="hair", squash=(1.05, 1.0, .82)))
    out.append(rock((0, -.09, .285), .098, "c:stonehair", seed=9, n=34, group="bun")); out.append(tube([(-.16, -.09, .33), (.16, -.09, .24)], .012, "c:red", nu=8, group="pin")); out.append(ball((-.165, -.09, .333), .026, "c:red", group="pin", nu=10, nv=6))
    for k in (-1, 1): out.append(rock((k * .175, -.01, -.02), .042, "c:stone", seed=3, n=18, group=f"ear{k}"))
    for p in out: p.xf(M)
    return out

def granite(clip, t, view, hi=False, pose=None):
    if clip == "dash" and not pose:                       # a battering ram: both fists first, slippers in the air
        P = dash(t, 82, (-18 * view.side, 10, 0), .42, .075, shift=.10, rise=.35); q = surge(t)
        P.arm = {k: dict(to=(k * (.34 - .04 * q), .30 - .08 * q, .30 + .70 * q), pole=(k, -.4, -.2), local=True) for k in (-1, 1)}
    else: P = pose or (walk(t, stride=.19, lift=.11, bob=.05, lean=12, swing=40, elbow=74, abduct=34, sway=.045, twist=14, head=(-18 * view.side, 14, 0)) if clip == "walk" else
                 idle(t, arm=(18, 40, 84, 0), splay=.03, breathe=.022, head=(-18 * view.side, 12, 0)))
    if not pose and clip != "dash": P.head = (P.head[0], P.head[1], 5 * sin(t) * (clip == "walk"))
    r = Rig(P, hip=.42, hw=.11, torso=.48, sw=.235, up=.27, fore=.26, ah=.075, neck=.19)
    out = []
    tor = loft([(-.06, .20, .17, .18), (.05, .205, .18, .18), (.20, .205, .185, .17), (.34, .20, .15, .165), (.44, .16, .11, .15), (.50, .09, .08, .10)], "gg_body", nu=44, sub=5, group="torso")
    blend_xf(tor, r.pelvis, r.chest0, 0, .2); out.append(tor); out += head_granite(r.head @ S(1.22))
    hem = at(r.pelvis, (0, 0, -.25)) if clip == "dash" and not pose else (P.root[0] * .5, 0, .17)
    sk = tube([at(r.pelvis, (0, 0, .03)), at(r.pelvis, (0, 0, -.10)), hem], [(0, .195), (.4, .235), (1, .27)], "gg_skirt", nu=40, group="skirt", ref=(0, 1, 0), asp=.92, cap0=.1, cap1=.02); out.append(sk)
    for k in (-1, 1):
        Q = r.arm_path(k)
        out.append(limb(Q, [(0, .085), (.15, .105), (.5, .095), (.84, .12), (1, .13)], "gg_sleeve", f"arm{k}", 0, .97, nu=22, cap1=.3))
        H = r.hand(k) @ T(0, 0, .15)
        out.append(rock((0, 0, 0), .235, "gg_fist", seed=11, n=46, group=f"fist{k}", squash=(.86, 1.0, .95)).xf(H))
        for i in range(4): out.append(rock((-k * .02, (.66 - i * .44) * .23, .165), .078, "c:stone", seed=20 + i, n=22, group=f"fist{k}k{i}").xf(H))
        out.append(rock((-k * .13, .20, .02), .085, "c:stone", seed=31, n=22, group=f"fist{k}t").xf(H))
        out.append(limb(r.leg_path(k), .062, "c:stone", f"leg{k}", .3, 1, nu=12))
        out += boot(r.footM[k], "c:red", L=.27, W=.088, ah=.075, H=.075, group=f"foot{k}")
        out.append(ball((0, .10, .012), .042, "c:white", group=f"pom{k}", nu=12, nv=8).xf(r.footM[k]))
    return out


# ================================================================= Sidekick
@mat("sk_helmet", "gold", shade=.0)
def _(P):
    x, y, z = P.x, P.y, P.z; a = np.abs(x); P.fill(a < .22, "red"); P.ink(np.abs(a - .22) < P.lw * .7)
    st = poly(x, z, star_pts(.40, .18) + (0, .40)); m = y > 0; d = np.where(m, st, 1); P.fill(d < 0, "white"); P.ink(np.abs(d) < P.lw * .7)

def star_pts(R_, r_, n=5, rot=90):
    a = np.radians(rot + np.arange(2 * n) * 180 / n); q = np.where(np.arange(2 * n) % 2 == 0, R_, r_); return np.stack([np.cos(a) * q, np.sin(a) * q], -1)

@mat("sk_face", "skin", shade=-.2, vis=False)
def _(P):
    x, y, z = P.x, P.y, P.z; f = y > 0
    mk = np.abs(z - .015) < .040; P.fill(mk, "ink")
    for k in (-1, 1): d = np.where(f, ell(x, z, k * .052, .012, .034, .034), 1); P.fill(d < 0, "white", True); P.fill(np.where(f, ell(x, z, k * .052 + .012, .010, .015, .018), 1) < 0, "ink", True)
    grin(P, f, .008, -.055, .045, .035, curl=.4, skew=.1)

@mat("sk_torso", "red")
def _(P):
    d = np.where(P.y > 0, poly(P.x, P.z, star_pts(.075, .033) + (0, .20)), 1); P.fill(d < 0, "white"); P.ink(np.abs(d) < P.lw * .6)
    P.fill(P.z < .045, "gold"); P.ink(np.abs(P.z - .045) < P.lw * .6)

def slingshot(M, s=1.0):
    out = [tube([(0, 0, -.06), (0, 0, .09)], .020, "c:brown", nu=10, group="sling")]
    for k in (-1, 1): out.append(tube(spline_path([(0, 0, .08), (k * .055, 0, .12), (k * .062, 0, .20)], 10), .017, "c:brown", nu=10, group="sling"))
    out.append(tube(spline_path([(-.062, 0, .19), (0, -.05, .175), (.062, 0, .19)], 10), .009, "c:red", nu=8, group="band"))
    return [p.xf(M @ S(s)) for p in out]

def sidekick(clip, t, view, hi=False, pose=None):
    P = pose or walk(t, stride=.20, lift=.12, bob=.06, lean=12, swing=44, elbow=60, abduct=26, head=(-16, 14, 0), wind=.55, twist=10)
    cs = 1 if view == "back" else -1
    if not pose: P.arm[cs] = (70 + 10 * sin(t), 30, 60, 0); P.head = (-16, 14, 6 * sin(t))
    r = Rig(P, hip=.36, hw=.07, torso=.30, sw=.13, up=.15, fore=.14, ah=.06, neck=.15)
    out = []
    tor = loft([(-.06, .09, .08, .09), (.04, .10, .085, .085), (.18, .125, .10, .09), (.26, .10, .075, .085), (.32, .05, .05, .05)], "sk_torso", nu=32, sub=4, group="torso"); blend_xf(tor, r.pelvis, r.chest0, 0, .12); out.append(tor)
    H = r.head
    out.append(ball((0, .01, -.01), (.125, .125, .125), "sk_face", group="head", n=2.2).xf(H)); out[-1].C = out[-1].C * .125; out[-1].scale = 1.0
    he = T(0, -.015, .085) @ R("x", 8)
    out.append(ball((0, 0, .015), (.205, .215, .185), "sk_helmet", group="helmet", nu=36, nv=20).xf(H @ he))
    out.append(tube([(.205 * math.sin(a), .215 * math.cos(a), -.035) for a in np.linspace(0, TAU, 33)], .024, "c:white", nu=10, group="rim").xf(H @ he))
    for k in (-1, 1):                                     # little helmet wings
        Q = spline_path([(k * .19, -.02, .03), (k * .27, -.08, .12), (k * .31, -.17, .20)], 14)
        out.append(ribbon(Q, [(0, .05), (.4, .062), (1, .008)], .03, "c:white", side=(0, 1, 1), group=f"wing{k}").xf(H @ he))
    for k in (-1, 1):
        Q = r.arm_path(k, sm=2)
        out.append(limb(Q, [(0, .042), (1, .036)], "c:red", f"arm{k}", 0, .7, nu=14)); out.append(limb(Q, .046, "c:gold", f"cuff{k}", .62, 1, nu=14, cap0=.3))
        hm = r.hand(k); out += fist(hm, .058, "c:gold", f"fist{k}", k=k, detail=True)
        if k == cs: out += slingshot(frame(at(hm, (0, 0, .045)), (cs * .15, .1, 1), ref=(0, 1, 0)), 1.35)
        Q = r.leg_path(k, sm=2); out.append(limb(Q, [(0, .068), (1, .045)], "c:red", f"leg{k}", 0, .8, nu=14)); out.append(limb(Q, .058, "c:gold", f"boot{k}", .55, 1, nu=14, cap0=.3))
        out += boot(r.footM[k], "c:gold", L=.20, W=.056, ah=.06, H=.055, group=f"foot{k}")
    out.append(cape(r, .62, .12, .34, "c:cyan", wind=P.wind, t=t, top=.32, back=.10, amp=.035, folds=2, nu=33, nv=21))
    return out


# ================================================================= Civilian
@mat("cv_coat", "teal")
def _(P):
    x, z = P.x, P.z; f = P.y > 0; ax = np.abs(x)
    v = f & (ax < .22 * np.clip(z - .30, 0, 1) * 1.6); P.fill(v, "white"); P.fill(v & (ax < .028), "magenta"); P.ink(f & (np.abs(ax - .22 * np.clip(z - .30, 0, 1) * 1.6) < P.lw * .6) & (z > .28))
    P.ink(f & (ax < P.lw * .4) & (z < .30))
    for zz in (.02, .24): P.ink(f & (np.hypot(x - .045, z - zz) < P.lw * 1.1))
    P.fill(np.abs(z - .12) < .028, "brown"); P.ink(np.abs(np.abs(z - .12) - .028) < P.lw * .5)

@mat("cv_skirt", "teal")
def _(P): P.ink((np.abs(P.x) < .05) ); P.ink(np.abs(P.y - .93) < P.lw * .8)

@mat("cv_scared", "skin", shade=-.12, vis=False)
def _(P): _civ_face(P, False)
@mat("cv_happy", "skin", shade=-.12, vis=False)
def _(P): _civ_face(P, True)

def _civ_face(P, happy):
    x, y, z = P.x, P.y, P.z; f = y > 0
    P.fill((y < -.02) & (z > -.08) | (z > .11), "brown")
    for k in (-1, 1):
        if happy: line(P, f, [(k * .058 - .030, .010), (k * .058, .042), (k * .058 + .030, .010)], 1.7, taper=(.6, .6))
        else:
            d = np.where(f, ell(x, z, k * .056, .022, .036, .042), 1); P.fill(d < 0, "white", True); P.ink(np.abs(d) < P.lw * .5); P.fill(np.where(f, ell(x, z, k * .056 + .008, .020, .013), 1) < 0, "ink", True)
        brow(P, f, k * .056, .088, .036, -16 if not happy else 8, .015)
    if happy: grin(P, f, .0, -.055, .058, .062, curl=.35, teeth=False, inner="deepred"); P.fill(f & (np.abs(x) < .045) & (z < -.045) & (z > -.060), "white", True); P.fill(f & (np.hypot(np.abs(x) - .092, z + .025) < .020), "blush", True)
    else: d = np.where(f, ell(x, z, 0, -.085, .034, .040), 1); P.fill(d < 0, "deepred", True); P.ink(np.abs(d) < P.lw * .7)

def civilian(clip, t, view, hi=False, pose=None):
    if clip == "cower":
        P = Pose(t=t, wind=.1); s = sin(t * 2)
        P.root = (.012 * s, -.02, -.13 + .012 * s); P.lean = 16; P.chest_lean = 6; P.head = (-20, 26, 4 * s); P.chest_yaw = 6
        P.arm = {-1: (165 + 4 * sin(t), 24 + 24 * sin(t), 16, -20), 1: dict(to=(.05, .23 + .01 * s, .40), pole=(1, -.2, -.8), local=True)}
        P.foot = {1: (.13, 0, 0), -1: (-.14, 0, -18)}
    else:
        h = max(0, math.sin(TAU * t)); c = max(0, -math.sin(TAU * t))
        P = Pose(t=t); P.root = (0, 0, .30 * h - .10 * c - .02); P.lean = -3; P.head = (-18, 20, 5 * sin(t)); P.chest_yaw = 4 * cos(t)
        P.arm = {k: (172 - 20 * c, 24 + 10 * h - 6 * c, 10 + 46 * c, -10) for k in (-1, 1)}
        P.foot = {1: (.07 + .05 * h, .26 * h, -30 * h), -1: (-.07 - .10 * h, .30 * h, -45 * h)}
    r = Rig(P, hip=.86, hw=.10, torso=.56, sw=.215, up=.27, fore=.25, ah=.08, neck=.21)
    out = []
    tor = loft([(-.08, .19, .15, .16), (.10, .165, .125, .13), (.30, .205, .15, .145), (.46, .21, .13, .14), (.54, .13, .09, .10), (.60, .07, .07, .07), (.68, .06, .06, .06)], "cv_coat", nu=44, sub=5, group="torso"); blend_xf(tor, r.pelvis, r.chest0, 0, .2); out.append(tor)
    H = r.head @ S(1.18)
    hd = [loft([(-.165, .045, .075, .03, 0, .02), (-.13, .085, .10, .06, 0, .01, 2.3), (-.04, .118, .108, .11), (.05, .120, .105, .125), (.13, .10, .085, .11)], "cv_happy" if clip == "cheer" else "cv_scared", nu=44, sub=5, group="head"),
          ball((0, .118, -.015), (.024, .032, .026), "c:blush", group="nose", nu=12, nv=8)]
    hd += [loft([(.112, .205, .195, .205), (.128, .205, .195, .205)], "c:brown", nu=36, sub=2, group="brim").xf(R("x", 7)), loft([(.12, .134, .128, .14), (.22, .128, .12, .13), (.265, .10, .095, .105)], "c:brown", nu=32, sub=4, group="crown").xf(R("x", 7)),
           loft([(.125, .139, .133, .145), (.165, .137, .131, .143)], "c:cream", nu=32, sub=2, group="hband").xf(R("x", 7))]
    for k in (-1, 1): hd.append(ball((k * .120, -.01, -.005), (.022, .028, .036), "c:skin", group=f"ear{k}", nu=10, nv=7))
    out += [p.xf(H) for p in hd]
    lo = np.array([P.root[0], -.02, P.root[2] + .46])
    out.append(tube([at(r.pelvis, (0, 0, .06)), at(r.pelvis, (0, 0, -.12)), lo], [(0, .175), (.4, .235), (1, .30)], "cv_skirt", nu=36, group="skirt", asp=1.05, cap0=.1, cap1=.02))
    for k in (-1, 1):
        Q = r.arm_path(k)
        out.append(limb(Q, [(0, .072), (.12, .088), (.5, .074), (1, .080)], "c:teal", f"arm{k}", 0, .93, nu=20, cap1=.2))
        out += open_hand(r.hand(k), .072, "c:skin", f"hand{k}", k=k, spread=1.3)
        Q = r.leg_path(k); out.append(limb(Q, [(0, .09), (1, .062)], "c:brown", f"leg{k}", 0, 1, nu=16)); out += boot(r.footM[k], "c:ink", L=.28, W=.072, ah=.08, H=.07, group=f"foot{k}")
    Q = spline_path([(-.13, -.06, .56), (-.10, .10, .53), (0, .15, .50), (.10, .10, .53), (.13, -.06, .56)], 20); out.append(tube(Q, .042, "c:cream", nu=12, group="scarf").xf(r.chest0))
    return out

SP_CHEV1 = np.array([(-.210, .518), (0, .358), (.210, .518), (.182, .440), (0, .292), (-.182, .440)])
SP_CHEV2 = np.array([(-.145, .352), (0, .245), (.145, .352), (.125, .298), (0, .198), (-.125, .298)])

@mat("sp_torso", "blue")
def _(P):
    x, z = P.x, P.z; f = P.y > 0; ax = np.abs(x)
    edge = np.interp(z, [0, .18, .36, .50], [.132, .128, .168, .195])
    side = (ax > edge) & (z > .120) & (z < .465)
    P.fill(side, "white"); P.ink((np.abs(ax - edge) < P.lw * .55) & (z > .120) & (z < .465))
    P.ink((ax > edge) & (np.abs(z - .465) < P.lw * .55))
    bk = (~f) & (ax < .042 + .075 * np.clip((z - .14) / .42, 0, 1)) & (z > .12) & (z < .57)
    P.fill(bk, "white"); P.ink((~f) & (np.abs(ax - (.042 + .075 * np.clip((z - .14) / .42, 0, 1))) < P.lw * .5) & (z > .12) & (z < .57))
    for chev in (SP_CHEV1, SP_CHEV2):
        d = np.where(f, poly(x, z, chev), 1.0)
        P.fill(d < 0, "white"); P.ink(np.abs(d) < P.lw * .65)
    P.fill(z > .580, "yellow"); P.ink(np.abs(z - .580) < P.lw * .6)
    P.fill(z < .122, "gold"); P.ink(np.abs(z - .122) < P.lw * .6)
    P.fill(z < .052, "blue"); P.ink(np.abs(z - .052) < P.lw * .6)
    for k in (-1, 1):
        P.ink(f & (np.abs(x - k * .096) < P.lw * .45) & (z > .056) & (z < .118))
    bk_pts = [(-.052, .112), (.052, .112), (.065, .087), (.052, .062), (-.052, .062), (-.065, .087)]
    db = np.where(f, poly(x, z, bk_pts), 1.0); P.fill(db < 0, "white"); P.ink(np.abs(db) < P.lw * .65)
    bk_in = [(-.030, .102), (.030, .102), (.038, .087), (.030, .072), (-.030, .072), (-.038, .087)]
    dc = np.where(f, poly(x, z, bk_in), 1.0); P.fill(dc < 0, "cyan", True); P.ink(np.abs(dc) < P.lw * .45)

@mat("sp_limb", "blue")
def _(P):
    q = np.abs(np.abs(P.x) - 1.57)
    P.fill(q < .38, "white"); P.ink(np.abs(q - .38) < P.lw * 3.6)

@mat("sp_glove", "gold")
def _(P):
    cut = .665 + .035 * np.cos(P.x)
    P.fill(P.y < cut, "white"); P.ink(np.abs(P.y - cut) < P.lw * 1.4)

@mat("sp_boot", "gold")
def _(P):
    cut = .585 + .035 * np.cos(P.x)
    P.fill(P.y < cut, "white"); P.ink(np.abs(P.y - cut) < P.lw * 1.4)

@mat("sp_scarf", "white", shade=-.25, vis=False, light=9)
def _(P):
    u, v = P.x, P.y; au = np.abs(u)
    k = 1.0 if P.lw > .019 else .62
    fr = np.clip(.10 + .30 * v ** 1.15, 0, .40)
    P.fill(dots(u * .32, v * 1.20, .095 * k, fr) & (v > .16) & (v < .78), "cyan")
    sl = (np.abs(au - .66) < .09) & (v > .06) & (v < .78)
    P.fill(sl, "cyan"); P.ink((np.abs(np.abs(au - .66) - .09) < P.lw * .45) & (v > .06) & (v < .78))
    P.fill((v > .765) & (v < .805), "yellow"); P.ink((np.abs(v - .765) < P.lw * .45) | (np.abs(v - .805) < P.lw * .45))
    P.fill(v > .845, "yellow"); P.ink(np.abs(v - .845) < P.lw * .5)

@mat("sp_visor", "cyan", shade=-9, vis=False, light=9)
def _(P):
    u, v = P.x, P.y; au = np.abs(u)
    P.fill(v > .64, "sky", True)
    s1 = np.abs(u + .34 - .62 * (v - .5)) < .11
    s2 = np.abs(u - .24 - .62 * (v - .5)) < .055
    P.fill(s1 | s2, "white", True)
    rim = (v < .17) | (v > .83) | (au > .89)
    P.fill(rim, "white", True)
    P.ink(((np.abs(v - .17) < .042) | (np.abs(v - .83) < .042)) & (au <= .89))
    P.ink((np.abs(au - .89) < .032) & (v >= .17) & (v <= .83))

@mat("sp_crest", "yellow", shade=-.12, light=.88)
def _(P):
    P.fill(P.x < -.55, "white"); P.ink(np.abs(P.x + .55) < .09)

@mat("sp_head", "skin", shade=-.06, vis=False)
def _(P):
    x, y, z = P.x, P.y, P.z; f = y > 0; ax = np.abs(x)
    dj = ell(x, z, 0, -.125, .096, .126)
    open_face = f & (dj < 0)
    cowl = ~open_face
    P.fill(cowl, "blue")
    P.fill(cowl & (ax < .040), "white")
    P.fill(cowl & (ax < .027), "yellow")
    P.ink(cowl & ((np.abs(ax - .027) < P.lw * .45) | (np.abs(ax - .040) < P.lw * .45)))
    P.ink(f & (np.abs(dj) < P.lw * .6))
    grin(P, f, .010, -.092, .052, .034, skew=.42, curl=.50, lines=0)
    line(P, f, [(-.028, -.145), (.002, -.152), (.032, -.144)], .9)
    line(P, f, [(0, -.170), (.002, -.190)], 1.0)
    for k in (-1, 1): line(P, f, [(k * .054, -.046), (k * .076, -.080), (k * .078, -.106)], .75)

def head_speedline(M, t=0.0, hi=False):
    out = []
    h = loft([(-.210, .058, .082, .02, 0, .020, 2.5), (-.180, .092, .106, .048, 0, .016, 2.7), (-.105, .118, .106, .095, 0, .010, 2.5),
              (-.015, .128, .110, .128, 0, .004, 2.3), (.070, .132, .112, .142, 0, 0, 2.2), (.140, .122, .100, .138, 0, -.004, 2.1), (.192, .080, .062, .095, 0, -.010)],
             "sp_head", nu=52, sub=5, group="head")
    h.bump((0, .110, -.180), (.045, .05, .04), (0, .022, -.005))
    out.append(h)
    nose = loft([(-.034, .018, .018, .016, 0, .024, 2), (-.016, .024, .028, .018, 0, .024, 2.1), (.012, .016, .016, .016, 0, .016), (.038, .012, .006, .012, 0, .01)],
                "c:skin", nu=14, sub=3, group="nose")
    out.append(nose.xf(T(0, .098, -.004)))
    aero = tube(spline_path([(0, -.03, .115), (0, -.12, .110), (0, -.215, .085)], 14), [(0, .118), (.45, .092), (1, .026)], "c:blue", nu=24, group="helmet_tail", asp=.88, cap0=.25, cap1=.4)
    out.append(aero)
    Q = spline_path([(0, .112, .125), (0, .055, .195), (0, -.060, .218), (0, -.185, .192), (0, -.255, .130)], 24)
    out.append(ribbon(Q, [(0, .016), (.15, .034), (.55, .042), (.88, .030), (1, .008)], .028, "sp_crest", side=(0, .18, 1), group="crest"))
    def vfn(u, v):
        ang = u * 1.24
        rx, ry = .138, .124
        zc = .038 + .026 * np.abs(u) ** 1.3 - .016 * np.exp(-(u * 3.5) ** 2)
        vh = .044 + .010 * (1 - np.abs(u) ** 1.5)
        x = rx * np.sin(ang)
        y = ry * np.cos(ang) + .018 * (1 - np.abs(u) ** 1.4)
        z = zc + (v - .5) * 2 * vh
        return x, y, z
    out.append(sheet(vfn, "sp_visor", 41, 15, group="visor", outer=(0, 1, 0)))
    for k in (-1, 1):
        out.append(ball((k * .132, -.010, .028), (.024, .042, .042), "c:white", group=f"earpod{k}", nu=16, nv=10))
        out.append(ball((k * .146, -.010, .028), (.012, .024, .024), "c:yellow", group=f"earcore{k}", nu=12, nv=8))
    for p in out: p.xf(M)
    return out

def heel_fin(M, k=1, group="fin"):
    Q = spline_path([(k * .058, -.035, -.015), (k * .078, -.105, .018), (k * .088, -.165, .052)], 12)
    f1 = ribbon(Q, [(0, .030), (.5, .038), (1, .006)], .014, "c:cyan", side=(0, .25, 1), group=group).xf(M)
    Q2 = spline_path([(k * .058, -.035, .006), (k * .076, -.095, .034), (k * .085, -.148, .062)], 10)
    f2 = ribbon(Q2, [(0, .014), (.5, .016), (1, .004)], .010, "c:white", side=(0, .25, 1), group=group + "t").xf(M)
    return [f1, f2]

def speedline(clip, t, view, hi=False, pose=None):
    if clip == "dash" and not pose:
        q = surge(t); P = Pose(t=t, wind=1.05); P.lean = 66 * q; P.root = (0, -.12 * q, .07 * q)
        P.head = (-14 * view.side, 10 + 14 * q, 0)
        P.arm = {
            1: dict(to=(.22 - .06 * q, .18 - .04 * q, .64 + .52 * q), pole=(1, -.3, -.2), local=True),
            -1: dict(to=(-.30, -.08 * q, .48 - .46 * q), pole=(-1, -.6, -.1), local=True),
        }
        P.foot = {1: (.44 * q, .34 * q, -12 * q), -1: (-.82 * q, .46 * q, -86 * q)}
    elif pose:
        P = pose
    elif clip == "walk":
        P = walk(t, stride=.38, lift=.23, bob=.055, lean=16, swing=52, elbow=86, abduct=15, twist=15, head=(-16 * view.side, 14, 0), wind=.84)
    else:
        P = idle(t, arm=(24, 24, 100, 14), splay=.10, breathe=.026, wind=.38, head=(-16 * view.side, 10, 0))
        b = sin(t)
        P.lean = 8 + 1.5 * b
        P.arm[1] = (36 - 3 * b, 22 + 2 * b, 106 + 3 * b, 16)
        P.arm[-1] = (10 - 2 * b, 26 + 2 * b, 94 + 3 * b, 12)
    r = Rig(P, hip=1.02, hw=.108, torso=.64, sw=.265, up=.30, fore=.28, ah=.09, neck=.24)
    out = []
    tor = loft([(-.12, .120, .105, .120, 0, 0, 2.2), (-.03, .148, .112, .126, 0, 0, 2.2), (.06, .150, .112, .118, 0, 0, 2.2),
                (.18, .156, .112, .110, 0, 0, 2.3), (.34, .196, .134, .122, 0, 0, 2.3), (.48, .236, .150, .138, 0, 0, 2.4),
                (.57, .230, .122, .126), (.63, .128, .086, .098), (.70, .064, .064, .066, 0, .01), (.79, .060, .060, .062, 0, .02)],
               "sp_torso", nu=52, sub=6, group="torso")
    for k in (-1, 1): tor.bump((k * .100, .148, .445), (.088, .072, .065), (0, .026, 0))
    blend_xf(tor, r.pelvis, r.chest0, .0, .2); out.append(tor)
    out += head_speedline(r.head @ S(1.22), t, hi)
    collar = spline_path([(-.105, -.055, .635), (-.088, .085, .610), (0, .115, .592), (.088, .085, .610), (.105, -.055, .635), (0, -.095, .632), (-.105, -.055, .635)], 26)
    out.append(tube(collar, .036, "c:white", nu=12, group="collar").xf(r.chest0))
    is_dash = clip == "dash" and not pose
    scarf_L = 1.12 if not is_dash else 1.05
    scarf_drop = 0.22 if is_dash else (0.55 if clip == "walk" else 0.85)
    scarf_hem = lambda u: 0.08 * np.abs(u)
    if pose:
        sc = cape(r, 1.15, .13, .22, "sp_scarf", group="scarf", top=.63, back=.11, wind=P.wind, t=t, folds=1.5, amp=.035, hem=scarf_hem, drop=.28, nu=41, nv=33, curl=.15, twist=-.35)
        vv = sc.C[:, 1]; uu = sc.C[:, 0]
        sc.V[:, 0] += .64 * vv ** 1.05 + .05 * np.sin(vv * math.pi * 1.4)
        sc.V[:, 1] += .36 * vv ** 1.15 - .14 * uu * vv
        sc.V[:, 2] += .32 * vv ** .85 + .10 * np.sin(vv * math.pi * 1.6) + .12 * uu * np.clip(vv * 1.5, 0, 1)
        out.append(sc)
    else:
        out.append(cape(r, scarf_L, .12, .22, "sp_scarf", group="scarf", top=.63, back=.11, wind=P.wind, t=t, folds=1.5, amp=.045, hem=scarf_hem, drop=scarf_drop, nu=37, nv=29, curl=.18, twist=view.mix(.35, 0) * view.side * (0.25 if is_dash else 1.0)))
    for k in (-1, 1):
        Q = r.arm_path(k)
        out.append(limb(Q, [(0, .074), (.12, .096), (.32, .078), (.48, .064), (.62, .076), (1, .052)], "sp_limb", f"arm{k}", 0, .72, nu=24))
        out.append(limb(Q, [(.59, .096), (.67, .092), (.9, .064), (1, .062)], "sp_glove", f"cuff{k}", .59, 1, nu=22, cap0=.15))
        H = r.hand(k); out += fist(H, .095, "c:gold", f"fist{k}", k=k, detail=True)
        Q = r.leg_path(k)
        out.append(limb(Q, [(0, .110), (.16, .116), (.42, .088), (.52, .074), (.64, .088), (1, .054)], "sp_limb", f"leg{k}", 0, .75, nu=26))
        out.append(limb(Q, [(.51, .106), (.58, .108), (.68, .100), (.9, .066), (1, .070)], "sp_boot", f"boot{k}", .51, 1, nu=24, cap0=.15))
        out += boot(r.footM[k], "c:gold", L=.32, W=.078, ah=.09, H=.080, group=f"foot{k}")
        out += heel_fin(r.footM[k], k=k, group=f"fin{k}")
        if is_dash:
            out += crackle(r.ank[k], .10, t + .35 * (k > 0), f"heel{k}", cols=("f:cyan", "f:yellow"))
    if is_dash:
        out += crackle(at(r.hand(1), (0, 0, .085)), .14, t + .15, "spark1", cols=("f:cyan", "f:yellow"))
    return out


CHARS = {"ampere": ampere, "moth": moth, "granite": granite, "speedline": speedline, "sidekick": sidekick, "civilian": civilian}
