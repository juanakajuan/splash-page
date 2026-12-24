"""Rank-and-file villains."""
from rig import *
from ink import *
from faces import *
from heroes_a import goon, head_goon

# ================================================================= Ninja
@mat("nj_head", "green", shade=-.1, vis=False)
def _(P):
    x, y, z = P.x, P.y, P.z; f = y > -.02
    sl = f & (np.abs(z - .015) < .042 + .10 * np.abs(x)); P.fill(sl, "ink"); 
    for k in (-1, 1):
        d = white_eye(P, y > 0, k * .056, .014, .044, .044, slant=20, cut=.05); P.fill((y > 0) & (np.hypot(x - k * .050 - .010, z - .012) < .012), "ink", True)
    bd = np.abs(z - .098) < .026; P.fill(bd, "orange"); P.ink(np.abs(np.abs(z - .098) - .026) < P.lw * .5)

@mat("nj_torso", "green")
def _(P):
    x, z = P.x, P.z; q = z - .30 - x * .9; m = P.y > 0
    P.ink(m & (np.abs(q) < P.lw * .7) & (z > .08)); P.fill(np.abs(z - .055) < .038, "orange"); P.ink(np.abs(np.abs(z - .055) - .038) < P.lw * .5)

@mat("nj_scarf", "orange", shade=-.35)
def _(P):
    P.fill((P.y > .80) & (P.y < .88), "purple")

def trail(p0, d, L, amp, t, n=30, droop=.15, ph=0.0, freq=1.1):
    """Path streaming from p0 along d with a travelling wave."""
    d = norm(d); s = np.linspace(0, 1, n); q = norm(np.cross(d, (0, 0, 1))); up = np.cross(q, d)
    w = np.sin(TAU * (t + ph - s * freq)) * amp * s ** .7; v = np.cos(TAU * (t + ph - s * freq)) * amp * .6 * s
    return np.asarray(p0) + d * (s * L)[:, None] + up * w[:, None] + q * v[:, None] - np.array([0, 0, 1]) * (droop * s ** 2)[:, None]

def ninja(clip, t, view, hi=False, pose=None):
    P = pose or walk(t, stride=.40, lift=.24, bob=.07, lean=34, swing=16, elbow=24, abduct=20, twist=16, head=(-16, 40, 0), sway=.0)
    if not pose:
        for k in (-1, 1): P.arm[k] = (-88 + k * 12 * cos(t), 24, 14, -14)      # arms streaming behind
    r = Rig(P, hip=.62, hw=.085, torso=.44, sw=.17, up=.22, fore=.21, ah=.07, neck=.17)
    out = []
    tor = loft([(-.08, .11, .09, .11), (.05, .115, .09, .10), (.18, .13, .10, .095), (.33, .165, .115, .11), (.41, .13, .085, .09), (.47, .06, .06, .06)], "nj_torso", nu=36, sub=5, group="torso"); blend_xf(tor, r.pelvis, r.chest0, 0, .15); out.append(tor)
    H = r.head @ S(1.32)
    hd = ball((0, 0, .01), (.128, .125, .140), "nj_head", group="head", n=2.3); hd.C = hd.V.copy(); hd.scale = 1; out.append(hd.xf(H))
    for i in (0, 1):                                       # head-band tails
        out.append(ribbon(trail((0, -.12, .10), (.05, -1, -.1 + .2 * i), .26, .05, t, ph=.3 * i), [(0, .022), (1, .034)], .015, "c:orange", side=(0, 0, 1), group=f"tail{i}").xf(H))
    nk = at(r.chest0, (0, -.02, .45))
    out.append(tube([nk + r.chest0[:3, :3] @ np.array([.125 * math.sin(a), .115 * math.cos(a), .02 * math.cos(a)]) for a in np.linspace(0, TAU, 25)], .058, "c:orange", nu=12, group="scarfring"))
    for i in (0, 1):
        out.append(ribbon(trail(nk + (0, -.08, .02), (.12 * (i * 2 - 1), -1, .12 + .10 * i), .92 - .22 * i, .13, t, ph=.22 * i, droop=.18), [(0, .050), (.5, .085), (1, .10)], .02, "nj_scarf", side=(.35, 0, 1), group=f"scarf{i}"))
    for k in (-1, 1):
        Q = r.arm_path(k)
        out.append(limb(Q, [(0, .055), (.15, .070), (.5, .052), (1, .046)], "c:green", f"arm{k}", 0, .72, nu=18)); out.append(limb(Q, .056, "c:purple", f"cuff{k}", .62, 1, nu=16, cap0=.3)); out += fist(r.hand(k), .066, "c:green", f"fist{k}", k=k, detail=True)
        Q = r.leg_path(k)
        out.append(limb(Q, [(0, .098), (.35, .092), (.6, .078), (1, .05)], "c:green", f"leg{k}", 0, .78, nu=20)); out.append(limb(Q, [(.6, .070), (1, .056)], "c:purple", f"wrap{k}", .62, 1, nu=16, cap0=.3))
        out += boot(r.footM[k], "c:ink", L=.24, W=.060, ah=.07, H=.055, group=f"foot{k}")
    M = r.chest0 @ T(0, -.14, .27) @ R("y", 42)            # katana across the back
    out.append(tube([(0, 0, -.42), (0, 0, .20)], .026, "c:ink", nu=10, group="sheath").xf(M)); out.append(tube([(0, 0, .22), (0, 0, .42)], .025, "c:orange", nu=10, group="hilt").xf(M)); out.append(ball((0, 0, .215), (.055, .055, .014), "c:brass", group="guard", nu=14, nv=6).xf(M))
    return out


# ================================================================= Robot
@mat("rb_chest", "steel", light=.93)
def _(P):
    x, y, z = P.x, P.y, P.z; f = y > .17; ax = np.abs(x)
    pn = np.where(f, np.maximum(ax - .185, np.abs(z - .02) - .135), 1); P.fill(pn < 0, "orange"); P.ink(np.abs(pn) < P.lw * .6)
    g = np.where(f, ell(x, z, -.085, .03, .066), 1); P.fill(g < 0, "cream"); P.ink(np.abs(g) < P.lw * .6); P.ink(f & stroke(x, z, [(-.085, .03), (-.05, .07)], P.lw * 1.1, smooth=False, taper=(1, 1)))
    for i in range(3): P.ink(f & (np.abs(z - .075 + i * .048) < P.lw * .7) & (x > .02) & (x < .15))
    for sx in (-1, 1):
        for sz in (-1, 1): P.ink((np.hypot(ax - .265, np.abs(z) - .215) < P.lw * 1.3) & (np.abs(y) > .17))

@mat("rb_head", "steel", light=.93)
def _(P):
    f = P.y > .15; P.ink(f & (np.abs(P.z + .115) < .034) & (np.abs(P.x) < .15)); 
    for i in np.linspace(-.12, .12, 6): P.fill(f & (np.abs(P.z + .115) < .026) & (np.abs(P.x - i) < .014), "steel")

@mat("rb_eye", "orange", shade=-9, vis=False, light=9)
def _(P):
    r = np.hypot(P.x, P.z); P.fill(r < .72, "flamein", True); P.fill(r < .30, "ink", True); P.fill(ell(P.x, P.z, -.30, .36, .16) < 0, "white", True)

def robot(clip, t, view, hi=False, pose=None):
    P = pose or walk(t, stride=.24, lift=.20, bob=.07, lean=2, swing=30, elbow=30, abduct=26, sway=.05, twist=12, head=(-14, 10, 0))
    if not pose: P.chest_roll = -7 * sin(t); P.head = (-14, 10, 9 * sin(t)); P.arm[1 if view == "back" else -1] = (60 + 5 * cos(2 * t), 22, 26, 0)
    gun = 1 if view == "back" else -1
    r = Rig(P, hip=.66, hw=.165, torso=.62, sw=.40, up=.27, fore=.24, ah=.10, neck=.30, foot_x=.18, toe=6)
    out = [box((0, 0, 0), (.64, .44, .56), "rb_chest", .16, group="chest").xf(r.chest0 @ T(0, 0, .40)), box((0, 0, 0), (.40, .32, .20), "c:darksteel", .2, group="hips").xf(r.pelvis @ T(0, 0, .02))]
    out.append(tube([(0, 0, -.12), (0, 0, .06)], .085, "c:darksteel", nu=16, group="neck", flat=False).xf(r.head @ T(0, 0, -.12)))
    H = r.head @ T(0, 0, .12)
    out.append(box((0, 0, 0), (.46, .38, .38), "rb_head", .20, group="head", taper=.92).xf(H))
    out.append(tube([(0, .14, .04), (0, .245, .04)], .128, "c:darksteel", nu=26, group="eyerim", cap1=.1, cap0=.1).xf(H)); out.append(ball((0, .24, .04), (.108, .05, .108), "rb_eye", group="eye", nu=26, nv=14).xf(H))
    for k in (-1, 1): out.append(tube([(k * .20, 0, 0), (k * .275, 0, 0)], .075, "c:orange", nu=16, group=f"bolt{k}", cap1=.3).xf(H))
    out.append(tube([(0, 0, .17), (0, 0, .34)], .016, "c:darksteel", nu=8, group="ant").xf(H)); out.append(ball((0, 0, .37), .046, "f:flame" if int(t * 8) % 2 else "c:orange", group="antb", nu=14, nv=8).xf(H))
    out.append(tube([(0, 0, .15), (0, 0, .20)], .10, "c:orange", nu=20, group="antbase", cap1=.4).xf(H))
    for k in (-1, 1):
        out.append(ball(r.sh[k], .115, "c:orange", group=f"sh{k}", nu=20, nv=12)); Q = r.arm_path(k, sm=1)
        out.append(limb(Q, .062, "c:darksteel", f"arm{k}", 0, .62, nu=14))
        H2 = frame(r.ha[k], r.ha[k] - r.el[k])
        if k == gun:
            out.append(tube([(0, 0, -.20), (0, 0, .02)], [(0, .085), (1, .115)], "c:steel", nu=20, group="gun1", cap0=.2, cap1=.1).xf(H2)); out.append(tube([(0, 0, .02), (0, 0, .05)], .15, "c:orange", nu=22, group="gun2", cap0=.05, cap1=.05).xf(H2))
            out.append(tube([(0, 0, .05), (0, 0, .24)], [(0, .085), (1, .040)], "c:steel", nu=18, group="gun3", cap0=.05, cap1=.1).xf(H2)); out.append(ball((0, 0, .28), .062, "f:lime", group="gun4", nu=14, nv=8).xf(H2))
        else:
            out.append(tube([(0, 0, -.18), (0, 0, .02)], [(0, .075), (1, .112)], "c:steel", nu=18, group=f"fa{k}", cap0=.2, cap1=.2).xf(H2))
            for j in (-1, 1): out.append(tube(spline_path([(0, j * .06, .02), (0, j * .125, .11), (0, j * .045, .21)], 12), [(0, .042), (1, .028)], "c:orange", nu=12, group=f"claw{k}{j}").xf(H2))
        out.append(limb(r.leg_path(k, sm=1), .070, "c:darksteel", f"leg{k}", 0, 1, nu=14)); out.append(ball(r.kn[k], .092, "c:orange", group=f"kn{k}", nu=16, nv=10))
        out.append(box((0, .05, -.005), (.25, .38, .19), "c:steel", .28, group=f"foot{k}", taper=.72).xf(r.footM[k]))
        out[-1].V[:, 2] = np.maximum(out[-1].V[:, 2], 0)
    return out


# ================================================================= Jet goon
@mat("jg_helmet", "orange", light=.86)
def _(P):
    x, y, z = P.x, P.y, P.z
    vz = np.where(y > .15, np.maximum(np.abs(x) - .74, np.abs(z - .02) - .36), 1); P.fill(vz < 0, "ink"); P.fill((vz < -.05) & (np.abs(z - x * .5 - .15) < .10), "lilac", True); P.ink(np.abs(vz) < P.lw)
    P.fill((np.abs(x) < .16) & (vz > 0), "cream"); P.ink((np.abs(np.abs(x) - .16) < P.lw * .5) & (vz > 0))
    P.fill(z < -.62, "darkpurple"); P.ink(np.abs(z + .62) < P.lw * .6)

@mat("jg_suit", "purple")
def _(P):
    x, z = P.x, P.z; f = P.y > 0
    for k in (-1, 1): q = np.abs(np.abs(x) - .10); P.fill((q < .028) & (z > .10), "orange"); P.ink((np.abs(q - .028) < P.lw * .5) & (z > .10))
    P.fill(np.abs(z - .06) < .04, "orange"); P.ink(np.abs(np.abs(z - .06) - .04) < P.lw * .5)
    b = np.where(f, ell(x, z, 0, .30, .055), 1); P.fill(b < 0, "cream"); P.ink(np.abs(b) < P.lw * .6)

@mat("jetflame", "flamein", shade=-9, vis=False, light=9)
def _(P):
    s = P.y; P.fill(P.nl < .62, "flame", True); P.fill(s > .72, "flame", True); P.fill((s < .35) & (P.nl > .80), "white", True)

def jetgoon(clip, t, view, hi=False, pose=None):
    P = pose or Pose(t=t)
    s = sin(t)
    if not pose:
        P.root = (.03 * sin(t), 0, .80 + .06 * sin(t)); P.lean = 20 + 3 * cos(t); P.head = (-16, 24, 4 * cos(t)); P.chest_roll = 4 * cos(t)
        far = 1 if view == "back" else -1
        P.arm = {far: (62 + 5 * s, 26, 34, 0), -far: (-30 + 6 * cos(t), 40, 50, 0)}
        P.foot = {1: (-.24 - .05 * s, .13 + .03 * cos(t) + P.root[2] , -48), -1: (-.02 - .05 * cos(t), .02 + .05 * s + P.root[2], -38)}
    far = 1 if view == "back" else -1
    r = Rig(P, hip=.74, hw=.11, torso=.58, sw=.28, up=.26, fore=.25, ah=.08, neck=.24)
    out = []
    tor = loft([(-.10, .14, .12, .14), (.02, .165, .14, .15), (.15, .175, .145, .14), (.35, .235, .165, .15), (.48, .245, .15, .15), (.56, .14, .10, .11), (.62, .08, .08, .08)], "jg_suit", nu=44, sub=5, group="torso"); blend_xf(tor, r.pelvis, r.chest0, 0, .2); out.append(tor)
    H = r.head @ S(1.12); out.append(ball((0, .01, .02), (.185, .195, .195), "jg_helmet", group="helmet", nu=40, nv=24).xf(H))
    for k in (-1, 1): out.append(tube([(k * .17, 0, .02), (k * .215, 0, .02)], .062, "c:darksteel", nu=16, group=f"ear{k}", cap1=.3).xf(H))
    J = r.chest0 @ T(0, -.24, .30)
    for k in (-1, 1):
        out.append(tube([(k * .15, 0, -.20), (k * .125, 0, .20)], .100, "m:steel", nu=22, group=f"tank{k}", cap1=1.0, cap0=.3).xf(J)); out.append(tube([(k * .137, 0, -.02), (k * .135, 0, .05)], .106, "c:orange", nu=22, group=f"tb{k}", cap0=.05, cap1=.05).xf(J))
        out.append(tube([(k * .152, 0, -.21), (k * .17, -.02, -.33)], [(0, .055), (1, .092)], "c:darksteel", nu=20, group=f"noz{k}", cap0=.1, cap1=.05).xf(J))
        p = at(J, (k * .17, -.02, -.32)); f = [0, .16, -.10, .10, .02, .20, -.06, .08][int(round(t * 8)) % 8] + .05 * k
        L = .62 + f; w = .10 * (1 + .5 * f); d = J[:3, :3] @ np.array([k * .22 + .05 * sin(2 * t + .2 * k), -.22, -1])
        Q = p + norm(d) * (np.linspace(0, 1, 16) * L)[:, None]
        out.append(tube(Q, [(0, .7 * w), (.28, w), (.65, .55 * w), (1, .01)], "jetflame", nu=16, group=f"fl{k}"))
        Qa = r.arm_path(k)
        out.append(limb(Qa, [(0, .085), (.12, .105), (.5, .080), (1, .070)], "c:purple", f"arm{k}", 0, .72, nu=20)); out.append(limb(Qa, [(.58, .095), (.7, .090), (1, .070)], "c:orange", f"cuff{k}", .6, 1, nu=18, cap0=.2))
        hm = r.hand(k); out += fist(hm, .088, "c:orange", f"fist{k}", k=k, detail=True)
        if k == far:
            G = frame(at(hm, (0, 0, .08)), hm[:3, 2] + np.array([0, .1, .1])) @ T(0, .06, 0)
            out += [tube([(0, 0, -.06), (0, 0, .16)], [(0, .065), (1, .075)], "c:steel", nu=16, group="gun", cap0=.8, cap1=.1).xf(G), tube([(0, 0, .16), (0, 0, .19)], .098, "c:green", nu=18, group="gunr", cap0=.05, cap1=.05).xf(G), tube([(0, 0, .19), (0, 0, .30)], [(0, .040), (1, .030)], "c:steel", nu=12, group="gunb").xf(G), ball((0, 0, .32), .044, "f:lime", group="guntip", nu=12, nv=8).xf(G)]
        Ql = r.leg_path(k); out.append(limb(Ql, [(0, .115), (.3, .108), (.55, .088), (1, .07)], "c:purple", f"leg{k}", 0, .8, nu=20)); out.append(limb(Ql, [(.58, .104), (1, .082)], "c:orange", f"boot{k}", .6, 1, nu=18, cap0=.2)); out += boot(r.footM[k], "c:orange", L=.30, W=.082, ah=.08, H=.08, group=f"foot{k}")
    return out


# ================================================================= Slime
@mat("sl_body", "green", shade=.02, vis=False, light=9)
def _(P):
    x, y, z = P.x, P.y, P.z; f = y > 0
    P.fill(z < .10 + .02 * np.sin(np.arctan2(y, x) * 7), "darkgreen")
    P.fill(ell(x, z, -.20, .60, .10, .055, 32) < 0, "white", True); P.fill(ell(x, z, -.315, .49, .030, .045, 20) < 0, "white", True)
    for (a, b, r) in ((.27, .30, .035), (-.30, .27, .028), (.20, .60, .03), (-.02, .16, .022)): d = np.where(f, ell(x, z, a, b, r), 1); P.fill(d < 0, "lime", True); P.ink(np.abs(d) < P.lw * .35)
    for k in (-1, 1):
        d = np.where(f, ell(x, z, k * .135, .44, .120, .125), 1); lid = .44 + .050 + .42 * (np.abs(x) - .135) ; vis = (d < 0) & (z < lid)
        P.fill(vis, "white", True); P.ink(np.abs(d) < P.lw * .6); P.ink(f & (d < 0) & (np.abs(z - lid) < P.lw * .9)); P.fill((d < -P.lw * .4) & (z > lid + P.lw * 1.0), "darkgreen", True)
        P.fill(vis & (np.hypot(x - k * .125 - .02, z - .415) < .050), "ink", True); P.fill(vis & (np.hypot(x - k * .125 - .005, z - .435) < .017), "white", True)
    mz = .235 - 2.2 * (x - .01) ** 2; m = np.where(f & (np.abs(x - .01) < .14), np.abs(z - mz) - .032 * np.sqrt(np.clip(1 - ((x - .01) / .14) ** 2, 0, 1)), 1)
    P.fill(m < 0, "ink", True)
    for q in (-.07, .08): P.fill((m < 0) & (np.abs(x - q) < .022) & (z < mz + .02), "white", True)

def slime(clip, t, view, hi=False, pose=None):
    a = t % 1; hop = max(0, math.sin(TAU * (a - .15))) if .15 < a < .65 else 0
    keys = np.array([[0, .78], [.10, .70], [.2, 1.12], [.4, 1.12], [.55, 1.10], [.66, .74], [.78, .94], [.90, 1.02], [1, .78]])
    from scipy.interpolate import CubicSpline as CS
    sq = float(CS(*keys.T, bc_type="periodic")(a)); w = 1 / math.sqrt(sq); z0 = .26 * hop
    wob = .05 * sin(2 * t)
    body = loft([(.0, .40, .40, .40), (.05, .44, .43, .43), (.13, .41, .39, .40), (.30, .36, .34, .36), (.48, .32, .30, .32), (.64, .24, .22, .25, .02, -.03), (.76, .12, .11, .13, .03, -.07), (.84, .045, .045, .05, .03, -.12)], "sl_body", nu=60, sub=6, group="body")
    v = body.V; th = np.arctan2(v[:, 1], v[:, 0]); k = np.clip(1 - v[:, 2] / .16, 0, 1); body.V[:, :2] *= (1 + .10 * k * np.cos(th * 6 + .6) * (1 - hop))[:, None]
    if view == "front": body.xf(R("z", -20))
    M = T(0, 0, z0) @ S(w, w, sq); body.xf(M); body.scale = 1
    h = np.clip(body.V[:, 2] - z0, 0, 1); body.V[:, 1] += (.10 * math.cos(TAU * a) * hop - .06 * (sq - 1) * 4) * h + 0; body.V[:, 0] += wob * h ** 2
    out = [body]
    for i, (x, y, r, ph) in enumerate(((.30, -.22, .050, .0), (-.34, -.12, .040, .35), (.10, -.42, .045, .6))):   # flung droplets
        b = (a + ph) % 1; out.append(ball((x * (1 + .5 * b), y - .10 * b, .08 + .75 * math.sin(math.pi * b) * .6 + .02), r * (1 - .5 * b) + .012, "c:green", group=f"dr{i}", nu=14, nv=9))
    return out


# ================================================================= Fuse
@mat("fs_body", "ink", shade=-.05, vis=False, light=.86)
def _(P):
    x, y, z = P.x, P.y, P.z; f = y > 0
    b = np.abs(z + .50) - .14; P.fill(b < 0, "orange"); P.ink(np.abs(b) < P.lw * .7)
    q = ((np.arctan2(y, x) / TAU * 14) % 1) < .5; P.fill((b < -P.lw) & q, "flamein")
    for k in (-1, 1):
        d = np.where(f, ell(x, z, k * .32, .20, .26, .33), 1); P.fill(d < 0, "white", True); P.ink(np.abs(d) < P.lw * .7)
        P.fill(np.where(f, ell(x, z, k * .32 - k * .04 + .05, .18, .085, .095), 1) < 0, "ink", True)
        P.fill(f & stroke(x, z, [(k * .14, .72), (k * .36, .70), (k * .56, .54)], .10), "orange", True)
    t = np.clip((x - .02) / .34, -1, 1); m = np.where(f, np.abs(z + .235 + .040 * np.sin(x * 26)) - .115 * np.sqrt(1 - t * t * .8), 1); m = np.maximum(m, np.abs(x - .02) - .34)
    P.fill(np.abs(m) < .045, "ink"); P.fill(m < 0, "white", True); P.ink((m < 0) & (np.abs(z + .235 + .040 * np.sin(x * 26)) < P.lw * .22))

def spark_star(c, r, f, group):
    g = int(round(f * 8)) % 8; out = [ball(c, r * .42, "f:spark", group=group, nu=12, nv=8)]
    for i in range(7):
        a = TAU * (i / 7 + .07 * (g % 2) + .03 * g); L = r * (1.25 if (i + g) % 2 else .80); d = np.array([math.cos(a) * .75, math.cos(a) * -.5, math.sin(a)])
        out.append(tube(np.asarray(c) + d * np.linspace(.1, L, 5)[:, None], [(0, r * .26), (1, .003)], "f:flamein" if i % 2 else "f:flame", nu=8, group=group))
    return out

def fuse(clip, t, view, hi=False, pose=None):
    P = pose or walk(t, stride=.26, lift=.18, bob=.08, lean=9, twist=14, sway=.03, head=(0, 0, 0))
    s2 = sin(2 * t)
    r = Rig(P, hip=.36, hw=.13, torso=.40, sw=.36, up=.20, fore=.20, ah=.075, foot_x=.13, neck=.2)
    B = r.chest0 @ T(0, 0, .34) @ R("y", 6 * sin(t)); out = [ball((0, 0, 0), (.395, .385, .395), "fs_body", group="body", nu=52, nv=30).xf(B @ R("z", -16 if view == "front" else 0) @ R("x", 27))]
    cap = B @ R("x", -8)
    out.append(tube([(0, 0, .36), (0, 0, .45)], .115, "m:darksteel", nu=22, group="cap", cap0=.1, cap1=.25).xf(cap))
    Q = spline_path([(0, 0, .45), (.02, -.02, .55), (-.02, -.08 + .02 * s2, .65), (.03, -.17 + .03 * s2, .69)], 18); out.append(tube(Q, .024, "c:cream", nu=10, group="fuse").xf(cap)); out += spark_star(at(cap, Q[-1]), .15, t, "spark")
    for k in (-1, 1):
        a = at(B, (k * .33, .02, .10)); h = at(B, (k * (.50 + .05 * sin(2 * t + .25 * k)), .10, .42 + .07 * sin(2 * t + .5 * (k > 0))))
        e, h = two_bone(a, h, .20, .20, (k, .1, -1)); Qa = smooth_path([a, e, h], 20, 2)
        out.append(tube(Qa, .050, "c:orange", nu=14, group=f"arm{k}")); out += open_hand(frame(h, h - e, (0, 1, .2)), .062, "c:cream", f"hand{k}", k=k, spread=1.6)
        out.append(limb(r.leg_path(k, sm=2), .062, "c:orange", f"leg{k}", .0, 1, nu=14)); out += boot(r.footM[k], "c:orange", L=.28, W=.085, ah=.075, H=.075, group=f"foot{k}")
    return out


# ================================================================= Brute
@mat("br_torso", "purple")
def _(P):
    x, z = P.x, P.z; f = P.y > 0; ax = np.abs(x); q = .0
    line(P, f, [(-.03, .72), (-.22, .66), (-.44, .74), (-.50, .86)], 1.7); line(P, f, [(.03, .72), (.22, .66), (.44, .74), (.50, .86)], 1.7)
    line(P, f, [(0, .94), (0, .60), (0, .22)], 1.1)
    for zz in (.55, .42, .30):
        for k in (-1, 1): line(P, f, [(k * .03, zz), (k * .11, zz - .02), (k * .18, zz + .01)], 1.1)
    line(P, ~f, [(0, 1.0), (0, .6), (0, .2)], 1.4)
    for k in (-1, 1): line(P, ~f, [(k * .10, .95), (k * .26, .80), (k * .22, .62)], 1.3)
    P.fill(z < .10, "orange"); P.ink(np.abs(z - .10) < P.lw * .7)
    b = np.where(f, ell(x, z, 0, .06, .14, .11), 1); P.fill(b < 0, "green"); P.ink(np.abs(b) < P.lw * .7); P.ink(f & (np.abs(ell(x, z, 0, .06, .085, .060)) < P.lw * .4))

@mat("br_head", "orange", shade=-.12, vis=False)
def _(P):
    x, y, z = P.x, P.y, P.z; f = y > 0
    P.fill(f & (z < -.035) & (np.abs(x) < .095), "lilac"); P.ink(f & (np.abs(z + .035) < P.lw * .4) & (np.abs(x) < .095))
    for k in (-1, 1): white_eye(P, f, k * .056, .035, .044, .046, slant=20, cut=.1); P.fill(f & (np.hypot(x - k * .054 - .010, z - .034) < .010), "ink", True)
    d = np.where(f, poly(x, z, [(-.068, -.115), (-.060, -.068), (0, -.056), (.075, -.062), (.08, -.115), (0, -.108)]), 1); P.fill(d < 0, "white", True); P.ink(np.abs(d) < P.lw * .6); P.ink((d < 0) & (np.abs(z + .087) < P.lw * .3))
    for q in (-.03, .005, .04): P.ink((d < 0) & (np.abs(x - q) < P.lw * .28))
    P.fill((np.abs(x) < .024) & (z > .06), "green"); P.ink((np.abs(np.abs(x) - .024) < P.lw * .35) & (z > .06))

def brute(clip, t, view, hi=False, pose=None):
    P = pose or walk(t, stride=.36, lift=.20, bob=.08, lean=15, swing=26, elbow=44, abduct=30, sway=.07, twist=13, head=(-18, 24, 0))
    r = Rig(P, hip=1.02, hw=.21, torso=1.05, sw=.66, up=.60, fore=.58, ah=.13, neck=.13, foot_x=.24, sy=.02)
    out = []
    tor = loft([(-.18, .25, .21, .23, 0, 0, 2.3), (-.02, .33, .25, .27, 0, 0, 2.3), (.12, .33, .24, .24, 0, 0, 2.4), (.32, .38, .27, .25, 0, 0, 2.4), (.60, .54, .33, .32, 0, 0, 2.5), (.82, .62, .33, .36, 0, 0, 2.5), (.98, .52, .25, .34), (1.10, .30, .16, .26, 0, -.02), (1.18, .14, .10, .14)], "br_torso", nu=60, sub=6, group="torso")
    for k in (-1, 1): tor.bump((k * .27, .32, .78), (.21, .16, .14), (0, .085, 0)); tor.bump((k * .30, -.05, 1.02), (.18, .2, .14), (0, 0, .10))
    blend_xf(tor, r.pelvis, r.chest0, .0, .4); out.append(tor)
    H = r.head @ T(0, .11, .04) @ S(1.18)
    h = loft([(-.155, .072, .085, .03, 0, .02, 2.7), (-.12, .098, .100, .06, 0, .01, 2.7), (-.02, .112, .098, .10, 0, 0, 2.4), (.07, .108, .098, .11), (.14, .07, .06, .08)], "br_head", nu=40, sub=5, group="head"); out.append(h.xf(H)); out.append(ball((0, .108, -.012), (.022, .024, .022), "c:orange", group="nose", nu=12, nv=8).xf(H))
    for k in (-1, 1):
        Q = r.arm_path(k)
        out.append(limb(Q, [(0, .20), (.10, .265), (.27, .225), (.40, .185), (.48, .155), (.62, .215), (.74, .205), (1, .125)], "c:purple", f"arm{k}", 0, 1, nu=30)); out.append(limb(Q, [(.80, .205), (.86, .195), (1, .155)], "c:orange", f"band{k}", .80, .98, nu=28, cap0=.15, cap1=.15))
        H2 = r.hand(k); out += fist(H2, .235, "c:purple", f"fist{k}", k=k, detail=True)
        Ql = r.leg_path(k); out.append(limb(Ql, [(0, .215), (.2, .21), (.45, .155), (.52, .14), (.65, .16), (1, .11)], "c:purple", f"leg{k}", 0, .8, nu=26)); out.append(limb(Ql, [(0, .235), (.2, .228), (.26, .222)], "c:orange", "torso", 0, .24, nu=26, cap1=.05))
        out.append(limb(Ql, [(.60, .188), (.68, .182), (1, .125)], "c:orange", f"boot{k}", .60, 1, nu=24, cap0=.15)); out += boot(r.footM[k], "c:orange", L=.44, W=.135, ah=.13, H=.13, group=f"foot{k}")
    return out


# ================================================================= Blank
@mat("bk_head", "sketch", shade=.12, vis=False)
def _(P):
    x, y, z = P.x, P.y, P.z; f = y > 0; b = P.lw
    P.fill(f & (np.abs(x - .012 * np.cos(z * 9)) < b * .75), "pblue", True); P.fill(np.abs(z - .015 - .10 * np.maximum(0, 0)) < b * .75, "pblue", True)
    for s in (-1, 1): P.fill(f & stroke(x, z, [(-.090, .015 + s * .090), (.098, .015 - s * .090)], b * 2.4, taper=(.5, .5)), "pblue", True)
    P.fill(np.abs(z + .10) < b * .5, "pblue", True)

@mat("bk_torso", "sketch", shade=.12)
def _(P):
    x, y, z = P.x, P.y, P.z; f = y > 0; b = P.lw
    P.fill(np.abs(x) < b * .8, "pblue", True)
    for zz in (.14, .40): P.fill(np.abs(z - zz + .05 * np.cos(x * 6)) < b * .75, "pblue", True)
    for s in (-1, 1): P.fill(f & stroke(x, z, [(-.18, .30 + s * .18), (.18, .30 - s * .18)], b * 1.3), "pblue", True)

@mat("bk_limb", "sketch", shade=.12)
def _(P):
    P.fill(np.abs(P.x - .5) < .085, "pblue", True); 
    for q in (.22, .72): P.fill(np.abs(P.y - q) < .014, "pblue", True)

@mat("bk_joint", "sketch", shade=.12)
def _(P): P.fill((np.abs(P.x) < .12) | (np.abs(P.z) < .12), "pblue", True)

def blank(clip, t, view, hi=False, pose=None):
    j = int(round(t * 8)) % 8; g = np.random.default_rng(j // 2)
    P = pose or walk(t, stride=.32, lift=.15, bob=.05, lean=13, swing=30, elbow=22, abduct=16, twist=10, head=(-16, 10, 0), sway=.03)
    if not pose: P.arm[-1] = (62 + 8 * sin(t), 18, 26, 0); P.arm[1] = (48 + 8 * cos(t), 18, 40, 0); P.head = (-16, 10, 12 * sin(t))
    r = Rig(P, hip=.98, hw=.11, torso=.62, sw=.27, up=.32, fore=.31, ah=.08, neck=.26)
    out = []
    ch = loft([(.17, .10, .09, .09), (.28, .17, .13, .12), (.45, .215, .15, .14), (.56, .18, .10, .11), (.62, .07, .06, .06)], "bk_torso", nu=36, sub=5, group="chest").xf(r.chest0); hp = loft([(-.12, .09, .09, .09), (-.02, .155, .12, .13), (.08, .14, .11, .11), (.14, .08, .07, .07)], "bk_torso", nu=36, sub=4, group="hips").xf(r.pelvis)
    out += [ch, hp, ball(at(r.chest0, (0, 0, .15)), .088, "bk_joint", group="waist", nu=20, nv=12), tube([at(r.chest0, (0, 0, .58)), at(r.head, (0, 0, -.12))], .045, "c:sketch", nu=12, group="neck")]
    H = r.head @ S(1.18); out.append(loft([(-.175, .045, .06, .03, 0, .025), (-.13, .082, .090, .06, 0, .01), (-.02, .118, .108, .115), (.08, .118, .105, .125), (.155, .07, .06, .08)], "bk_head", nu=44, sub=5, group="head").xf(H))
    for k in (-1, 1):
        for a, b, (r0, r1), nm in ((r.sh[k], r.el[k], (.066, .050), "ua"), (r.el[k], r.ha[k], (.058, .040), "fa"), (r.hipj[k], r.kn[k], (.098, .066), "th"), (r.kn[k], r.ank[k], (.074, .045), "sh")):
            out.append(tube(smooth_path([a, b], 12, 0), [(0, r0 * .8), (.25, r0), (1, r1)], "bk_limb", nu=20, group=f"{nm}{k}"))
        for c, rr, nm in ((r.sh[k], .080, "js"), (r.el[k], .058, "je"), (r.kn[k], .074, "jk"), (r.hipj[k], .085, "jh")): out.append(ball(c, rr, "bk_joint", group=f"{nm}{k}", nu=18, nv=11))
        out += open_hand(r.hand(k), .072, "c:sketch", f"hand{k}", k=k); out += boot(r.footM[k], "c:sketch", L=.29, W=.070, ah=.08, H=.07, group=f"foot{k}")
    # construction lines that overshoot the figure
    w = lambda s: g.normal(0, s, 3)
    def pen(pts, rr=.011, n=16): out.append(tube(spline_path(np.array(pts) + g.normal(0, .010, (len(pts), 3)), n), rr, "f:pblue", nu=6, group="pen"))
    top = at(H, (0, 0, .30)); pen([top, at(H, (.01, 0, .17))]); pen([at(r.chest0, (-.40, 0, .555)), at(r.chest0, (-.25, 0, .565))]); pen([at(r.chest0, (.25, 0, .565)), at(r.chest0, (.40, 0, .55))])
    a = np.linspace(0, TAU * .94, 26); e = .05 * (j % 2)
    pen([at(H, (.165 * math.cos(q + e), .02, -.01 + .215 * math.sin(q + e))) for q in a], .008, 40)
    return out

CHARS = {"ninja": ninja, "robot": robot, "jetgoon": jetgoon, "slime": slime, "fuse": fuse, "brute": brute, "blank": blank}
