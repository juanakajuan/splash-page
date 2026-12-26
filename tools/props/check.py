"""python3 check.py   verifies every prop, icon and word against contract.py by reading the shipped files. Exit 1 on any miss."""
from __future__ import annotations

import hashlib
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import contract as c

DTYPE = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
bad: list[str] = []
icon_art: dict[bytes, str] = {}


def need(ok: bool, what: str) -> None:
    if not ok:
        bad.append(what)


class Glb:
    def __init__(self, path: Path) -> None:
        raw = path.read_bytes()
        magic, _, total = struct.unpack("<4sII", raw[:12])
        assert magic == b"glTF" and total == len(raw), f"{path} is not a GLB"
        n = struct.unpack("<I", raw[12:16])[0]
        self.doc = json.loads(raw[20 : 20 + n])
        self.bin = raw[20 + n + 8 :]

    def read(self, i: int) -> np.ndarray:
        a = self.doc["accessors"][i]
        v = self.doc["bufferViews"][a["bufferView"]]
        dt, w = DTYPE[a["componentType"]], WIDTH[a["type"]]
        out = np.frombuffer(self.bin, dt, a["count"] * w, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, w).astype(np.float64)
        return out / np.iinfo(dt).max if a.get("normalized") else out


def prop(name: str, p: c.Prop) -> str:
    f = c.PROPS_DIR / f"{name}.glb"
    if not f.exists():
        bad.append(f"{name}: missing")
        return name
    g = Glb(f)
    nodes = g.doc["nodes"]
    need(not g.doc.get("textures") and not g.doc.get("images"), f"{name}: has textures")
    roots = g.doc["scenes"][0]["nodes"]
    need(len(roots) == 1, f"{name}: {len(roots)} root nodes")
    root = nodes[roots[0]]
    need(not {"translation", "rotation", "scale", "matrix"} & root.keys(), f"{name}: root transform not applied")
    names = {nodes[i]["name"] for i in root.get("children", [])}
    need(names == set(p.nodes), f"{name}: child nodes {names}, wanted {p.nodes}")
    mats = [m["name"] for m in g.doc["materials"]]
    need(any("glow" in m for m in mats) == p.glow, f"{name}: glow material is {'missing' if p.glow else 'unexpected'}")
    tris, pts, cols, box = 0, [], [], {}
    for node in [root, *(nodes[i] for i in root.get("children", []))]:
        need(not {"rotation", "scale"} & node.keys(), f"{name}/{node['name']}: rotation or scale left on node")
        off = np.array(node.get("translation", [0, 0, 0]), float)
        for pr in g.doc["meshes"][node["mesh"]]["primitives"]:
            at = pr["attributes"]
            need("COLOR_0" in at, f"{name}/{node['name']}: no COLOR_0")
            need("TEXCOORD_0" not in at, f"{name}: has UVs")
            v = g.read(at["POSITION"]) + off
            pts.append(v)
            box.setdefault(node["name"], []).append(v)
            if "COLOR_0" in at:
                cols.append(g.read(at["COLOR_0"])[:, :3])
            idx = g.read(pr["indices"]).astype(int).reshape(-1, 3)
            tris += len(idx)
            e = v[idx]
            fn, vn = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), g.read(at["NORMAL"])[idx[:, 0]]
            size = np.linalg.norm(fn, axis=1)
            need(not ((fn * vn).sum(1)[size > 1e-7] < -0.1 * size[size > 1e-7]).any(), f"{name}: winding disagrees with normals")
    v = np.concatenate(pts)
    lo, hi = v.min(0), v.max(0)
    for ax, want in zip("xyz", (p.x, p.y, p.z), strict=True):
        s = (hi - lo)["xyz".index(ax)]
        need(want[0] <= s <= want[1] + 1e-4, f"{name}: {ax} size {s:.2f} outside {want}")
    if p.origin == "ground":
        need(abs(lo[1]) < 0.03, f"{name}: lowest point y={lo[1]:.3f}, not on the ground")
    else:
        need(abs(lo[1] + hi[1]) / 2 < 0.06 * (hi - lo).max(), f"{name}: not centred in y ({lo[1]:.2f}..{hi[1]:.2f})")
    colour = np.concatenate(cols)
    need(len(np.unique(colour.round(2), axis=0)) >= 2, f"{name}: vertex colours are flat")
    need(tris <= p.budget, f"{name}: {tris} triangles over {p.budget}")
    if "lid" in names:
        hinge = np.array(next(n for n in nodes if n["name"] == "lid").get("translation", [0, 0, 0]))
        lid = np.concatenate(box["lid"])
        need(abs(hinge[2] - lid[:, 2].min()) < 0.05 and hinge[2] < 0, f"{name}: lid pivot z={hinge[2]:.2f} is not at the back edge")
    return f"{name:13s} {tris:5d} tris  {hi[0] - lo[0]:5.2f} x {hi[1] - lo[1]:5.2f} x {hi[2] - lo[2]:5.2f} m  off-centre x {(lo[0] + hi[0]) / 2:+.2f} z {(lo[2] + hi[2]) / 2:+.2f}"


def image(folder: Path, name: str, size: tuple[int, int]) -> None:
    f = folder / f"{name}.png"
    if not f.exists():
        bad.append(f"{f.name}: missing")
        return
    im = Image.open(f)
    need(im.size == size and im.mode == "RGBA", f"{f.name}: {im.size} {im.mode}, wanted {size} RGBA")
    a = np.asarray(im.convert("RGBA"))
    if folder == c.ICONS_DIR:
        digest = hashlib.sha256(a.tobytes()).digest()
        original = icon_art.setdefault(digest, name)
        need(original == name, f"{name}: same artwork as {original}")
    rim = np.concatenate([a[0, :, 3], a[-1, :, 3], a[:, 0, 3], a[:, -1, 3]])
    need(rim.max() < 40, f"{f.name}: art is cut off at the edge (alpha {rim.max()})")
    need(a[..., 3].max() == 255 and a[..., 3].mean() > 60, f"{f.name}: nearly empty")
    need((a[..., :3][a[..., 3] == 0] > 200).all(), f"{f.name}: dark pixels under clear alpha will fringe")


for n, p in c.PROPS.items():
    print(prop(n, p))
for n in c.ICONS:
    image(c.ICONS_DIR, n, c.ICON_SIZE)
for n in c.WORDS:
    image(c.WORDS_DIR, n, c.WORD_SIZE)
image(c.SCRAPS.parent, c.SCRAPS.stem, (c.SCRAP_GRID[0] * c.SCRAP_CELL, c.SCRAP_GRID[1] * c.SCRAP_CELL))
for folder, want, ext in ((c.PROPS_DIR, c.PROPS, "glb"), (c.ICONS_DIR, c.ICONS, "png"), (c.WORDS_DIR, c.WORDS, "png")):
    extra = {f.name for f in folder.iterdir() if f.suffix != ".import"} - {f"{n}.{ext}" for n in want}
    need(not extra, f"{folder.name}: stray files {sorted(extra)}")
print(f"{len(c.PROPS)} props, {len(c.ICONS)} icons, {len(c.WORDS)} words checked")
print("\n".join(f"FAIL {b}" for b in bad) or "ALL OK")
sys.exit(bool(bad))
