"""Captain Halftone and the hired goon."""
from rig import *
from ink import *
from faces import *

# ================================================================= Captain Halftone

@mat("ht_torso", "red")
def _(P):
    f = P.y > 0
    # muscle ink
    line(P, f, [(-.02, .47), (-.13, .445), (-.24, .49), (-.27, .55)], 1.5); line(P, f, [(.02, .47), (.13, .445), (.24, .49), (.27, .55)], 1.5)
    line(P, f, [(0, .40), (0, .30), (0, .20)], .9)
    for z in (.36, .285): 
        for k in (-1, 1): line(P, f, [(k * .02, z), (k * .06, z - .012), (k * .10, z + .004)], .9)
    for k in (-1, 1): line(P, f, [(k * .17, .40), (k * .15, .30), (k * .12, .19)], .9)
    b = P.y < 0
    line(P, b, [(0, .62), (0, .40), (0, .2)], 1.0)
    # emblem: white disc, solid block H
    d = np.where(f, ell(P.x, P.z, 0, .560, .200, .180), 1); P.fill(d < 0, "white")
    x, z = np.abs(P.x), np.abs(P.z - .560)
    P.fill(f & (((np.abs(x - .078) < .030) & (z < .100)) | ((x < .08) & (z < .028))), "blue", True)
    P.ink(np.abs(d) < P.lw * .7)
    # trunks and belt
    P.fill(P.z < .150, "gold"); P.ink(np.abs(P.z - .150) < P.lw * .6)
    P.fill(P.z < .070, "red"); P.ink(np.abs(P.z - .070) < P.lw * .6)
    bk = np.where(f, ell(P.x, P.z, 0, .110, .066, .060), 1); P.fill(bk < 0, "white"); P.ink(np.abs(bk) < P.lw * .7)
    P.fill(np.where(f, ell(P.x, P.z, 0, .110, .032, .030), 1) < 0, "cyan", True)

@mat("ht_cape", "white", shade=-0.30, vis=False, light=9)
def _(P):
    u, v = P.x, P.y
    fr = np.clip(.15 + .36 * v ** 1.2, 0, .52)
    k = 1.0 if P.lw > .019 else .62; P.fill(dots(u * .70, v * 1.32, .105 * k, fr), "cyan")
    P.fill((v > .955), "gold"); P.ink(np.abs(v - .955) < P.lw * .45)

@mat("ht_head", "skin", shade=-0.05, vis=False)
def _(P):
    x, y, z = P.x, P.y, P.z; f = y > 0.0
    hair = z > np.where(y > .02, .115 + .35 * np.maximum(0, .1 - np.abs(x)) * .2, np.where(y > -.035, -.03 - (y + .035) * 0, -.10))
    side = (np.abs(x) > .10) & (y > -.04) & (y < .035) & (z > -.045)
    P.fill(hair | side, "hairblack")
    # mask
    zz = z - .035
    mk = f & (np.abs(zz + .02 * np.cos(x * 22)) < .052 + .05 * np.clip(np.abs(x) - .05, 0, .1)) | ((y > -.03) & (y <= 0.0) & (np.abs(zz) < .03))
    P.fill(mk & ~(hair & (z > .115)), "cyan")
    edge = f & (np.abs(np.abs(zz + .02 * np.cos(x * 22)) - (.052 + .05 * np.clip(np.abs(x) - .05, 0, .1))) < P.lw * .4); P.ink(edge & (z < .115))
    for k in (-1, 1):
        white_eye(P, f, k * .062, .038, .042, .040, slant=12, cut=.1)
        brow(P, f, k * .062, .083, .050, 12, .021)
    # mouth, chin
    d = grin(P, f, .012, -.112, .062, .040, skew=.35, curl=.45, lines=0)
    line(P, f, [(-.035, -.168), (0, -.176), (.04, -.168)], .9)
    line(P, f, [(0, -.198), (.002, -.225)], 1.1)
    for k in (-1, 1): line(P, f, [(k * .055, -.045), (k * .085, -.085), (k * .088, -.12)], .8)

@mat("ht_hair", "hairblack", shade=-0.1, light=.80)
def _(P): pass

@mat("ht_glove", "gold")
def _(P):
    s = P.y; P.fill(s < .665, "white"); P.ink(np.abs(s - .665) < P.lw * 1.2)

@mat("ht_boot", "gold")
def _(P):
    s = P.y; P.fill(s < .575, "white"); P.ink(np.abs(s - .575) < P.lw * 1.2)

def head_halftone(M, t=0.0, hi=False):
    out = []
    h = loft([(-.245, .070, .100, .02, 0, .015, 2.6), (-.215, .108, .122, .05, 0, .015, 2.9), (-.13, .136, .118, .10, 0, .012, 2.8), (-.03, .145, .118, .135, 0, .005, 2.4),
              (.06, .150, .122, .160, 0, 0, 2.2), (.14, .140, .108, .155, 0, 0, 2.1), (.195, .095, .07, .11)], "ht_head", nu=56, sub=6, group="head")
    h.bump((0, .13, -.215), (.05, .06, .045), (0, .030, -.006)).bump((0, .12, .078), (.11, .05, .03), (0, .014, 0))
    for k in (-1, 1): h.bump((k * .09, .10, -.05), (.05, .06, .05), (0, .012, 0))
    out.append(h)
    nose = loft([(-.040, .024, .020, .02, 0, .03, 2), (-.022, .031, .034, .02, 0, .03, 2.2), (.01, .021, .020, .02, 0, .02), (.05, .016, .006, .02, 0, .01)], "c:skin", nu=16, sub=3, group="nose")
    out.append(nose.xf(T(0, .105, 0)))
    for k in (-1, 1): out.append(ball((k * .150, -.015, .005), (.022, .032, .050), "c:skin", group=f"ear{k}", nu=14, nv=8))
    # pompadour: a tight cap plus five locks that rise off the hairline, roll forward and sweep back
    out.append(loft([(.06, .150, .02, .166, 0, -.012), (.12, .158, .100, .174, 0, -.006), (.18, .146, .118, .160, 0, .0), (.225, .10, .09, .115, 0, -.01)], "ht_hair", nu=40, sub=5, group="hair"))
    for i in range(5):
        q = (i - 2) / 2; h = .048 * (1 - .5 * q * q) - .016 * q; lean = .060 + .02 * q
        Q = spline_path([(q * .118 - .012, .112 - .035 * q * q, .125), (q * .125 + lean * .5, .168 - .05 * q * q, .185), (q * .115 + lean, .150 - .05 * q * q, .235 + h), (q * .100 + lean, .03, .262 + h), (q * .090 + lean * .6, -.10, .225 + h * .5), (q * .070, -.185, .13)], 30)
        out.append(tube(Q, [(0, .006), (.10, .026), (.24, .047), (.45, .054), (.75, .040), (1, .008)], "ht_hair", nu=18, group=f"lock{i}", asp=.9))
    for p in out: p.xf(M)
    return out

ARM = [(0, .118), (.10, .152), (.26, .130), (.36, .120), (.48, .092), (.60, .112), (.70, .108), (.92, .068), (1, .066)]
LEG = [(0, .158), (.18, .165), (.40, .118), (.50, .098), (.62, .122), (.72, .112), (.92, .070), (1, .075)]

def halftone(clip, t, view, hi=False, pose=None):
    if pose: P = pose
    elif clip == "dash":                                  # flat out behind one fist
        P = dash(t, 86, (-14 * view.side, 8, 0), 1.02, .10, shift=.17); q = surge(t); P.wind = .14
        P.arm = {1: dict(to=(.36 - .08 * q, .30 - .20 * q, .70 + .62 * q), pole=(1, -.2, -.3), local=True), -1: dict(to=(-.38, -.02, .06), pole=(-1, -.6, 0), local=True)}
    else:                                                 # fists on hips
        P = hover(t, head=(-14 * view.side, 8, 0), wind=view.mix(.18, .30))
        P.arm = {k: dict(to=(k * .245, .05, .055 + .008 * sin(t)), pole=(k, -.35, -.1), local=True) for k in (-1, 1)}
    r = Rig(P, hip=1.02, hw=.125, torso=.74, sw=.385, up=.34, fore=.31, ah=.10, neck=.265)
    out = []
    tor = loft([(-.12, .150, .125, .135, 0, 0, 2.3), (-.03, .188, .135, .160, 0, 0, 2.3), (.05, .182, .132, .145, 0, 0, 2.3), (.17, .176, .130, .125, 0, 0, 2.3), (.34, .245, .165, .150, 0, 0, 2.4),
                (.50, .325, .200, .185, 0, 0, 2.5), (.62, .345, .195, .195, 0, 0, 2.5), (.71, .300, .150, .165), (.78, .165, .105, .130), (.86, .088, .088, .092, 0, .015), (.98, .080, .085, .085, 0, .03)],
               "ht_torso", nu=64, sub=6, group="torso")
    for k in (-1, 1): tor.bump((k * .16, .19, .555), (.13, .10, .085), (0, .045, .004))
    blend_xf(tor, r.pelvis, r.chest0, .0, .22); out.append(tor)
    nk = loft([(-.16, .086, .085, .085, 0, -.015), (0, .084, .08, .09)], "c:skin", nu=20, sub=3, group="neck"); out.append(nk.xf(r.head @ T(0, 0, -.13)))
    out += head_halftone(r.head @ S(1.16), t, hi)
    for k in (-1, 1):
        Q = r.arm_path(k)
        out.append(limb(Q, ARM, "c:red", f"arm{k}", 0, .70, nu=26))
        out.append(limb(Q, [(.60, .118), (.665, .112), (.67, .112), (.9, .082), (1, .082)], "ht_glove", f"cuff{k}", .60, 1.0, nu=26, cap0=.15))
        out += fist(r.hand(k), .125, "c:gold", f"fist{k}", k=k, detail=True)
        Q = r.leg_path(k)
        out.append(limb(Q, LEG, "c:red", f"leg{k}", 0, .75, nu=26))
        out.append(limb(Q, [(.52, .128), (.575, .134), (.68, .128), (.9, .086), (1, .09)], "ht_boot", f"boot{k}", .52, 1.0, nu=26, cap0=.15))
        out += boot(r.footM[k], "c:gold", L=.37, W=.098, ah=.10, H=.10, group=f"foot{k}")
    if hasattr(P, "cape"): out.append(cape(r, mat="ht_cape", t=t, **P.cape))
    else:
        k = 1 - surge(t) if clip == "dash" and not pose else 1                     # flat out, the cape needs no help to be seen
        out.append(cape(r, 1.52, .31, view.mix(.74, .88), "ht_cape", wind=P.wind, t=t, top=.80, back=.21, amp=.085, folds=2.0, twist=view.mix(.50, 0) * view.side * k, curl=view.mix(0, .35) * k, along=k < 1))
    for k in (-1, 1): out.append(ball((k * .200, .115, .745), (.050, .034, .050), "c:gold", group=f"clasp{k}", nu=14, nv=8).xf(r.chest0))
    return out


# ================================================================= Goon
@mat("goon_shirt", "lilac")
def _(P):
    P.fill((np.floor(P.z / .062) % 2) == 0, "purple")
    P.fill(P.z < .0, "darkpurple"); P.ink(np.abs(P.z) < P.lw)

@mat("goon_sleeve", "lilac")
def _(P):
    P.fill((np.floor(P.y * 9.5) % 2) == 0, "purple"); P.ink(np.abs(P.y - .60) < P.lw * 2)

@mat("goon_head", "skin2", shade=-.05, vis=False)
def _(P):
    x, y, z = P.x, P.y, P.z; f = y > 0
    P.fill((z > .02) & (y < .0), "hairblack"); P.fill((np.abs(x) > .1) & (y < .03) & (z > -.02), "hairblack")
    P.fill(f & (z < -.075 + .10 * np.abs(x)), "skin3")            # stubble
    mk = (y > -.05) & (np.abs(z - .035) < .050 + .012 * np.cos(x * 40)); P.fill(mk, "ink")
    for k in (-1, 1): eye(P, f, k * .055, .036, .038, .030, slant=16, look=(.3, -.1), pupil=.42, lid=1.0)
    for k in (-1, 1): P.fill(f & (ell(x, z, k * .055, .072 , .05, .018, k * 18) < 0), "ink")
    # sneer with a gold tooth
    d = grin(P, f, .02, -.105, .058, .030, skew=.7, curl=-.3, lines=0); P.fill((d < -P.lw * .5) & (x > .03), "gold", True)

def head_goon(M):
    out = [loft([(-.205, .085, .105, .03, 0, .01, 2.8), (-.165, .135, .128, .07, 0, .01, 2.9), (-.08, .150, .120, .12, 0, 0, 2.6), (.02, .136, .112, .135), (.10, .128, .10, .135), (.15, .09, .07, .10)],
                "goon_head", nu=48, sub=5, group="head")]
    out.append(ball((0, .135, -.02), (.036, .045, .040), "c:blush", group="nose", nu=16, nv=10))
    for k in (-1, 1): out.append(ball((k * .148, -.01, -.005), (.028, .034, .050), "c:skin2", group=f"ear{k}", nu=14, nv=8))
    cap = loft([(.095, .150, .135, .160, 0, -.01), (.125, .185, .165, .20, 0, -.01), (.175, .175, .165, .19, 0, -.02), (.21, .10, .10, .12, 0, -.03)], "c:orange", nu=36, sub=5, group="cap")
    out.append(cap)
    br = loft([(.066, .125, .165, .01, 0, .09, 2.2), (.092, .13, .155, .01, 0, .09, 2.2)], "c:darkorange", nu=30, sub=2, group="brim").xf(T(0, -.01, .035) @ R("x", 6)); out.append(br)
    out.append(ball((0, -.03, .225), (.022, .022, .014), "c:darkorange", group="btn", nu=10, nv=6))
    for p in out: p.xf(M)
    return out

def club(M, L=.62):
    out = [tube([(0, 0, z) for z in np.linspace(-.12, L, 20)], [(0, .030), (.2, .030), (.5, .055), (.85, .092), (1, .080)], "c:brown", nu=18, group="club")]
    out.append(tube([(0, 0, z) for z in np.linspace(.36, .42, 6)], .088, "c:orange", nu=18, group="clubband", cap0=.1, cap1=.1))
    return [p.xf(M) for p in out]

def goon(clip, t, view, hi=False, pose=None):
    P = pose or walk(t, stride=.27, lift=.15, bob=.06, lean=10, swing=34, elbow=52, abduct=22, head=(-18, 18, 0), twist=9)
    a = P.arm[1]                                           # club shoulder: raised, shaking with each step
    if not pose: P.arm[1 if view == "back" else -1] = (62 + 14 * sin(t), 34, 66 + 12 * sin(t + .15), 0)
    r = Rig(P, hip=.74, hw=.125, torso=.66, sw=.34, up=.29, fore=.27, ah=.09, neck=.20)
    out = []
    tor = loft([(-.10, .150, .13, .15), (0, .195, .165, .165), (.12, .215, .195, .165, 0, 0, 2.3), (.32, .270, .205, .175, 0, 0, 2.4), (.50, .305, .185, .185, 0, 0, 2.5), (.60, .270, .15, .16),
                (.68, .15, .11, .12), (.74, .115, .105, .10)], "goon_shirt", nu=48, sub=5, group="torso")
    blend_xf(tor, r.pelvis, r.chest0, 0, .2); out.append(tor)
    out += head_goon(r.head @ S(1.12))
    cs = 1 if view == "back" else -1
    for k in (-1, 1):
        Q = r.arm_path(k)
        out.append(limb(Q, [(0, .095), (.12, .125), (.35, .105), (.5, .085), (.62, .10)], "goon_sleeve", f"arm{k}", 0, .60, nu=22))
        out.append(limb(Q, [(.5, .075), (.66, .088), (1, .062)], "c:skin2", f"fore{k}", .5, 1, nu=20))
        H = r.hand(k); out += fist(H, .110, "c:skin2", f"fist{k}", k=k, detail=True)
        if k == cs: out += club(frame(at(H, (0, 0, .085)), (cs * .25, -.18 + .22 * sin(t), 1)))
        Q = r.leg_path(k)
        out.append(limb(Q, [(0, .145), (.3, .125), (.5, .105), (.85, .105), (1, .098)], "c:darkpurple", f"leg{k}", 0, .97, nu=22))
        out += boot(r.footM[k], "c:ink", L=.34, W=.095, ah=.09, H=.085, group=f"foot{k}")
    return out

CHARS = {"halftone": halftone, "goon": goon}
