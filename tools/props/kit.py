"""Vertex-coloured mesh builder. Works in game space (metres, +Y up, +Z front); converts on export."""
from __future__ import annotations

import math
import random
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

V3 = tuple[float, float, float]
V2 = tuple[float, float]
Colour = str
Face = tuple[int, ...]


def star(points: int, r: float, inner: float, phase: float = 0) -> list[V2]:
    return [((r if i % 2 == 0 else inner) * math.sin(math.pi * (i / points + phase)),
             (r if i % 2 == 0 else inner) * math.cos(math.pi * (i / points + phase))) for i in range(points * 2)]


def linear(hex_colour: Colour) -> tuple[float, float, float, float]:
    """glTF defines COLOR_0 as linear, so convert the palette's sRGB hex here."""
    h = hex_colour.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i : i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2], 1.0)


class Model:
    def __init__(self, name: str) -> None:
        self.name = name
        self.verts: list[Vector] = []
        self.faces: list[tuple[Face, Colour, bool]] = []
        self.children: list[tuple[Model, V3]] = []
        self._m: list[Matrix] = [Matrix.Identity(4)]

    # -- transforms ---------------------------------------------------------------
    @contextmanager
    def at(self, x: float = 0, y: float = 0, z: float = 0, rx: float = 0, ry: float = 0, rz: float = 0,
           s: float | V3 = 1) -> Iterator[None]:
        """Nested transform; angles in degrees."""
        sc = (s, s, s) if isinstance(s, (int, float)) else s
        rot = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix().to_4x4()
        self._m.append(self._m[-1] @ Matrix.Translation((x, y, z)) @ rot @ Matrix.Diagonal((*sc, 1)))
        try:
            yield
        finally:
            self._m.pop()

    # -- raw geometry -------------------------------------------------------------
    def solid(self, verts: Sequence[V3], faces: Sequence[Face], colour: Colour | Sequence[Colour],
              glow: bool = False, drop: Callable[[Vector], bool] | None = None) -> None:
        """Add a closed solid. Winding is fixed from the signed volume, then `drop(normal)` removes hidden faces."""
        vs = [self._m[-1] @ Vector(v) for v in verts]
        c = sum(vs, Vector()) / len(vs)
        vol = 0.0
        for f in faces:
            a = vs[f[0]] - c
            for i in range(1, len(f) - 1):
                vol += a.dot((vs[f[i]] - c).cross(vs[f[i + 1]] - c))
        base = len(self.verts)
        self.verts += vs
        for i, f in enumerate(faces):
            if drop is not None:
                p, q, r = (Vector(verts[j]) for j in f[:3])
                n = (q - p).cross(r - p)
                if vol < 0:
                    n = -n
                if n.length > 0 and drop(n.normalized()):
                    continue
            col = colour if isinstance(colour, str) else colour[i]
            idx = tuple(base + j for j in (f if vol >= 0 else f[::-1]))
            self.faces.append((idx, col, glow))

    def quad(self, pts: Sequence[V3], facing: V3, colour: Colour, glow: bool = False) -> None:
        """A single flat polygon whose normal is turned towards `facing`."""
        vs = [self._m[-1] @ Vector(p) for p in pts]
        n = (vs[1] - vs[0]).cross(vs[2] - vs[0])
        want = self._m[-1].to_3x3() @ Vector(facing)
        base = len(self.verts)
        self.verts += vs
        idx = tuple(range(base, base + len(vs)))
        self.faces.append((idx if n.dot(want) > 0 else idx[::-1], colour, glow))

    # -- primitives ---------------------------------------------------------------
    def box(self, x: float, y: float, z: float, w: float, h: float, d: float, colour: Colour, b: float = 0,
            glow: bool = False, hide: str = "", top: tuple[float, float] = (1, 1), top_colour: Colour | None = None) -> None:
        """Box centred on x/z, standing on y. b = chamfer, top = x/z taper, hide = any of 'btlrfk' (bottom top left right front bacK)."""
        hx, hz = w / 2, d / 2

        def taper(p: V3) -> V3:
            k = (p[1] - y) / h if h else 0
            return (x + (p[0] - x) * (1 + (top[0] - 1) * k), p[1], z + (p[2] - z) * (1 + (top[1] - 1) * k))

        dirs = {"b": (0, -1, 0), "t": (0, 1, 0), "l": (-1, 0, 0), "r": (1, 0, 0), "f": (0, 0, 1), "k": (0, 0, -1)}
        hidden = [Vector(dirs[k]) for k in hide]
        drop = (lambda n: any(n.dot(v) > 0.95 for v in hidden)) if hidden else None
        if b <= 0:
            vs = [taper((x + sx * hx, y + (h if sy else 0), z + sz * hz)) for sy in (0, 1) for sz in (-1, 1) for sx in (-1, 1)]
            fs: list[Face] = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
            self.solid(vs, fs, [colour, top_colour or colour] + [colour] * 4, glow, drop)
            return
        b = min(b, hx * 0.98, hz * 0.98, h * 0.49)
        idx: dict[tuple[int, int, int, int], int] = {}
        vs = []
        cy, hy = y + h / 2, h / 2
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    for ax in range(3):
                        p = [sx * (hx - b), sy * (hy - b), sz * (hz - b)]
                        p[ax] += (sx, sy, sz)[ax] * b
                        idx[(sx, sy, sz, ax)] = len(vs)
                        vs.append(taper((x + p[0], cy + p[1], z + p[2])))
        fs = []
        cols: list[Colour] = []

        def key(ax: int, s: int, u: int, v: int, keep: int) -> int:
            t = [0, 0, 0]
            t[ax], t[(ax + 1) % 3], t[(ax + 2) % 3] = s, u, v
            return idx[(t[0], t[1], t[2], keep)]

        for ax in range(3):
            for s in (-1, 1):
                f = [key(ax, s, u, v, ax) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                fs.append(tuple(f if s > 0 else f[::-1]))
                cols.append(top_colour if top_colour and ax == 1 and s > 0 else colour)
        for ax in range(3):  # edges running along ax
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                a1, a2 = (ax + 1) % 3, (ax + 2) % 3
                f = [key(ax, -1, u, v, a1), key(ax, 1, u, v, a1), key(ax, 1, u, v, a2), key(ax, -1, u, v, a2)]
                fs.append(tuple(f if u * v < 0 else f[::-1]))
                cols.append(colour)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    f = [idx[(sx, sy, sz, k)] for k in range(3)]
                    fs.append(tuple(f if sx * sy * sz > 0 else f[::-1]))
                    cols.append(colour)
        self.solid(vs, fs, cols, glow, drop)

    def lathe(self, x: float, y: float, z: float, prof: Sequence[V2], colour: Colour | Sequence[Colour], seg: int = 12,
              glow: bool = False, phase: float = 0.5, squash: float = 1, hide: str = "") -> None:
        """Revolve (radius, height) pairs, bottom to top, about Y. colour may be given per band. hide 'b'/'t' drops caps."""
        n = len(prof)
        vs: list[V3] = []
        rings: list[list[int]] = []
        for r, h in prof:
            if r <= 1e-6:
                rings.append([len(vs)] * seg)
                vs.append((x, y + h, z))
                continue
            rings.append([len(vs) + i for i in range(seg)])
            for i in range(seg):
                a = 2 * math.pi * (i + phase) / seg
                vs.append((x + r * math.sin(a), y + h, z + r * squash * math.cos(a)))
        band = [colour] * (n - 1) if isinstance(colour, str) else list(colour)
        fs: list[Face] = []
        cols: list[Colour] = []
        for k in range(n - 1):
            lo, hi = rings[k], rings[k + 1]
            for i in range(seg):
                j = (i + 1) % seg
                f = [lo[i], lo[j], hi[j], hi[i]]
                f = [v for q, v in enumerate(f) if v not in f[:q]]
                if len(f) >= 3:
                    fs.append(tuple(f))
                    cols.append(band[k])
        ends: list[tuple[str, list[int], Colour]] = [("b", rings[0][::-1], band[0]), ("t", rings[-1], band[-1])]
        closers: list[int] = []
        for tag, ring, c in ends:
            if ring[0] != ring[1]:
                if tag in hide:
                    closers.append(len(fs))
                fs.append(tuple(ring))
                cols.append(c)
        before = len(self.faces)
        self.solid(vs, fs, cols, glow)
        for i in reversed(closers):
            del self.faces[before + i]

    def cyl(self, x: float, y: float, z: float, r: float, h: float, colour: Colour, seg: int = 10, r2: float | None = None,
            glow: bool = False, hide: str = "", phase: float = 0.5) -> None:
        self.lathe(x, y, z, [(r, 0), (r if r2 is None else r2, h)], colour, seg, glow, phase, hide=hide)

    def ball(self, x: float, y: float, z: float, r: float, colour: Colour, seg: int = 10, rings: int = 6, s: V3 = (1, 1, 1),
             glow: bool = False) -> None:
        prof = [(r * math.sin(math.pi * i / rings), -r * math.cos(math.pi * i / rings)) for i in range(rings + 1)]
        prof[0], prof[-1] = (0.0, -r), (0.0, r)
        with self.at(x, y, z, s=s):
            self.lathe(0, 0, 0, prof, colour, seg, glow)

    def prism(self, pts: Sequence[V2], z0: float, z1: float, colour: Colour, glow: bool = False, side: Colour | None = None,
              hide: str = "", shrink: float = 1) -> None:
        """Extrude an XY outline from z0 to z1. `shrink` scales the z1 end for a chamfered look. hide: 'k' z0 cap, 'f' z1 cap."""
        n = len(pts)
        cx, cy = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
        vs = [(px, py, z0) for px, py in pts] + [(cx + (px - cx) * shrink, cy + (py - cy) * shrink, z1) for px, py in pts]
        fs: list[Face] = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        fs += [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
        before = len(self.faces)
        self.solid(vs, fs, [side or colour] * n + [colour] * 2, glow)
        if "f" in hide:
            del self.faces[before + n + 1]
        if "k" in hide:
            del self.faces[before + n]

    def tube(self, path: Sequence[V3], r: float | Sequence[float], colour: Colour, seg: int = 6, glow: bool = False,
             caps: bool = True) -> None:
        ps = [Vector(p) for p in path]
        rs = [r] * len(ps) if isinstance(r, (int, float)) else list(r)
        vs: list[V3] = []
        t0 = (ps[1] - ps[0]).normalized()
        up = Vector((0, 1, 0)) if abs(t0.y) < 0.9 else Vector((1, 0, 0))
        u = t0.cross(up).normalized()
        for i, p in enumerate(ps):
            t = ((ps[min(i + 1, len(ps) - 1)] - p).normalized() + (p - ps[max(i - 1, 0)]).normalized()).normalized()
            u = (u - t * u.dot(t)).normalized()
            w = t.cross(u)
            for k in range(seg):
                a = 2 * math.pi * (k + 0.5) / seg
                q = p + (u * math.cos(a) + w * math.sin(a)) * rs[i]
                vs.append((q.x, q.y, q.z))
        fs: list[Face] = []
        for i in range(len(ps) - 1):
            for k in range(seg):
                j = (k + 1) % seg
                fs.append((i * seg + k, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k))
        n = len(fs)
        fs += [tuple(range(seg))[::-1], tuple(range((len(ps) - 1) * seg, len(ps) * seg))]
        before = len(self.faces)
        self.solid(vs, fs, colour, glow)
        if not caps:
            del self.faces[before + n :]

    def loft(self, secs: Sequence[tuple[float, float, float, float, float]], colour: Colour | Sequence[Colour],
             glow: bool = False) -> None:
        """Body along Z through chamfered-rectangle sections (z, half width, y bottom, y top, chamfer)."""
        vs: list[V3] = []
        for z, hw, y0, y1, c in secs:
            c = min(c, hw * 0.95, (y1 - y0) * 0.48)
            vs += [(-hw + c, y0, z), (hw - c, y0, z), (hw, y0 + c, z), (hw, y1 - c, z), (hw - c, y1, z), (-hw + c, y1, z),
                   (-hw, y1 - c, z), (-hw, y0 + c, z)]
        n = len(secs)
        fs: list[Face] = [(i * 8 + k, i * 8 + (k + 1) % 8, i * 8 + 8 + (k + 1) % 8, i * 8 + 8 + k) for i in range(n - 1) for k in range(8)]
        band = [colour] * (n - 1) if isinstance(colour, str) else list(colour)
        cols = [band[i] for i in range(n - 1) for _ in range(8)] + [band[0], band[-1]]
        fs += [tuple(range(8))[::-1], tuple(range(8 * n - 8, 8 * n))]
        self.solid(vs, fs, cols, glow)

    def blob(self, x: float, y: float, z: float, r: float, tones: tuple[Colour, Colour, Colour], s: V3 = (1, 1, 1), sub: int = 2,
             seed: int = 0, jitter: float = 0.1) -> None:
        """Faceted foliage or rock ball coloured by how far each face looks up: (top, middle, underside)."""
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
        rng = random.Random(seed)
        vs = [tuple(c * k for c, k in zip(v.co * (1 + rng.uniform(-jitter, jitter)), s, strict=True)) for v in bm.verts]
        fs = [tuple(v.index for v in f.verts) for f in bm.faces]
        cols = [tones[0] if f.normal.y > 0.45 else tones[1] if f.normal.y > -0.25 else tones[2] for f in bm.faces]
        bm.free()
        with self.at(x, y, z):
            self.solid([(a, b, c) for a, b, c in vs], fs, cols)

    def disc(self, x: float, y: float, z: float, r: float, colour: Colour, seg: int = 12, glow: bool = False, facing: V3 = (0, 0, 1),
             phase: float = 0.0) -> None:
        """Flat regular polygon facing +Z (or +Y when facing is (0,1,0))."""
        pts: list[V3] = []
        for i in range(seg):
            a = 2 * math.pi * (i + phase) / seg
            u, v = r * math.sin(a), r * math.cos(a)
            pts.append((x + u, y + v, z) if facing[2] else (x + u, y, z + v))
        self.quad(pts, facing, colour, glow)

    def rect(self, x: float, y: float, z: float, w: float, h: float, colour: Colour, glow: bool = False) -> None:
        """Flat rectangle facing +Z, centred on x, standing on y."""
        self.quad([(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y + h, z), (x - w / 2, y + h, z)], (0, 0, 1), colour, glow)

    def tris(self) -> int:
        return sum(len(f) - 2 for f, _, _ in self.faces) + sum(c.tris() for c, _ in self.children)

    # -- output -------------------------------------------------------------------
    def to_object(self, origin: V3 = (0, 0, 0)) -> bpy.types.Object:
        me = bpy.data.meshes.new(self.name)
        ox, oy, oz = origin
        me.from_pydata([(v.x - ox, -(v.z - oz), v.y - oy) for v in self.verts], [], [f for f, _, _ in self.faces])
        slots = sorted({g for _, _, g in self.faces})
        for g in slots:
            me.materials.append(material(glow=g))
        attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        for poly, (_, col, glow) in zip(me.polygons, self.faces, strict=True):
            poly.material_index = slots.index(glow)
            poly.use_smooth = False
            rgba = linear(col)
            for li in poly.loop_indices:
                attr.data[li].color = rgba
        me.color_attributes.active_color = attr
        me.color_attributes.render_color_index = 0
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        for child, pivot in self.children:
            co = child.to_object(pivot)
            co.parent = ob
            co.location = (pivot[0], -pivot[2], pivot[1])
        return ob


def material(glow: bool) -> bpy.types.Material:
    name = "prop_glow" if glow else "prop"
    if (found := bpy.data.materials.get(name)) is not None:
        return found
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Color"
    nt.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 1.0
    if glow:
        bsdf.inputs["Emission Color"].default_value = (1, 1, 1, 1)
        bsdf.inputs["Emission Strength"].default_value = 0.6
    return m


def export(model: Model, out: Path) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    model.to_object()
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", export_yup=True, export_apply=True,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_texcoords=False,
                              export_animations=False, export_skins=False, export_morph=False, export_cameras=False,
                              export_lights=False)
