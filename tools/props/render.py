"""Contact sheet of the exported GLBs, seen like the game sees them (50 degrees down, toon bands, sun shadow, ink lines).

blender -b --factory-startup -P render.py -- OUT.png COLS SPACING_X SPACING_Z DIST FOV YAW PITCH name [name...]
COLS negative: every prop gets its own tile, camera fitted to it, -COLS tiles per row (spacing, DIST ignored).
A name may carry a turn in degrees: building_a@180. "longbox!" opens the lid."""
import math
import sys
import tempfile
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent))
from contract import PROPS, PROPS_DIR
from kit import linear

args = sys.argv[sys.argv.index("--") + 1 :]
out, cols, sx, sz, dist, fov, yaw, pitch = args[0], int(args[1]), *map(float, args[2:8])
names = args[8:]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
tiles = cols < 0
cols = abs(cols)
if tiles:
    sx = sz = 80.0
rows = math.ceil(len(names) / cols)
groups: list[list[bpy.types.Object]] = []
for i, spec in enumerate(names):
    opened = spec.endswith("!")
    name, _, turn = spec.rstrip("!").partition("@")
    before = set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=str(PROPS_DIR / f"{name}.glb"))
    new = [o for o in sc.objects if o not in before]
    groups.append(new)
    root = next(o for o in new if o.parent is None)
    x, z = (i % cols - (cols - 1) / 2) * sx, (i // cols - (rows - 1) / 2) * sz
    lift = 0.0 if PROPS[name].origin == "ground" else 0.9
    root.matrix_world = Matrix.Translation((x, -z, lift)) @ Matrix.Rotation(math.radians(float(turn or 0)), 4, "Z") @ root.matrix_world
    if opened:
        lid = next(o for o in new if o.name.startswith("lid"))
        lid.rotation_mode = "XYZ"
        lid.rotation_euler = Euler((math.radians(-105), 0, 0))
bpy.ops.mesh.primitive_plane_add(size=2000)
ground = bpy.context.object


def mat(name: str) -> tuple[bpy.types.Material, bpy.types.NodeTree, bpy.types.Node]:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    e = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(e.outputs[0], o.inputs[0])
    return m, nt, e


def toon(name: str, flat: str | None, glow: bool) -> bpy.types.Material:
    m, nt, e = mat(name)
    if flat:
        src = nt.nodes.new("ShaderNodeRGB")
        src.outputs[0].default_value = linear(flat)
        col = src.outputs[0]
    else:
        src = nt.nodes.new("ShaderNodeVertexColor")
        col = src.outputs[0]
    if glow:
        nt.links.new(col, e.inputs[0])
        return m
    d = nt.nodes.new("ShaderNodeBsdfDiffuse")
    s = nt.nodes.new("ShaderNodeShaderToRGB")
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.interpolation = "CONSTANT"
    r.color_ramp.elements[0].color = (0.30, 0.31, 0.52, 1)
    r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = 0.62, (1, 1, 1, 1)
    mid = r.color_ramp.elements.new(0.25)
    mid.color = (0.66, 0.65, 0.78, 1)
    x = nt.nodes.new("ShaderNodeMix")
    x.data_type, x.blend_type = "RGBA", "MULTIPLY"
    x.inputs[0].default_value = 1
    nt.links.new(d.outputs[0], s.inputs[0])
    nt.links.new(s.outputs[0], r.inputs[0])
    nt.links.new(col, x.inputs[6])
    nt.links.new(r.outputs[0], x.inputs[7])
    nt.links.new(x.outputs[2], e.inputs[0])
    return m


def data_pass(kind: str) -> bpy.types.Material:
    m, nt, e = mat(kind)
    if kind == "normal":
        g = nt.nodes.new("ShaderNodeNewGeometry")
        v = nt.nodes.new("ShaderNodeVectorMath")
        v.operation = "MULTIPLY_ADD"
        v.inputs[1].default_value = v.inputs[2].default_value = (0.5, 0.5, 0.5)
        nt.links.new(g.outputs["Normal"], v.inputs[0])
        nt.links.new(v.outputs[0], e.inputs[0])
    else:
        c = nt.nodes.new("ShaderNodeCameraData")
        nt.links.new(c.outputs["View Z Depth"], e.inputs[0])
    return m


lit, glow, street = toon("t", None, False), toon("g", None, True), toon("s", "#8d8fa6", False)
for o in sc.objects:
    if o.type == "MESH":
        for slot in o.material_slots:
            slot.material = glow if "glow" in slot.material.name else lit
ground.data.materials.append(street)

sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle = 3.6, 0.0
sun.rotation_euler = Vector((0.55, 0.42, -0.95)).to_track_quat("-Z", "Y").to_euler()
sc.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.angle = math.radians(fov)
cam.data.clip_end = 600
sc.collection.objects.link(cam)
sc.camera = cam
a, p = math.radians(yaw), math.radians(pitch)
back = Vector((math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p)))
cam.rotation_euler = (-back).to_track_quat("-Z", "Y").to_euler()


def aim(target: Vector, distance: float) -> None:
    cam.location = target + back * distance


def fit(objs: list[bpy.types.Object]) -> None:
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == "MESH" for c in o.bound_box]
    mid = sum(pts, Vector()) / len(pts)
    aim(mid, max((q - mid).length for q in pts) / math.sin(math.radians(fov) / 2) * 0.92)


w = bpy.data.worlds.new("w")
sc.world = w
w.color = (0, 0, 0)

sc.render.engine = "BLENDER_EEVEE"
RX, RY = (600, 560) if tiles else (1800, 1100)
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.eevee.taa_render_samples = 16
sc.render.image_settings.file_format = "OPEN_EXR"
sc.render.image_settings.color_depth = "32"
sc.view_settings.view_transform = "Raw"


def shot(override: bpy.types.Material | None, samples: int) -> np.ndarray:
    sc.view_layers[0].material_override = override
    sc.eevee.taa_render_samples = samples
    f = Path(tempfile.mkdtemp()) / "p.exr"
    sc.render.filepath = str(f)
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(str(f))
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(im.size[1], im.size[0], 4)[::-1, :, :3].copy()


normal_mat, depth_mat = data_pass("normal"), data_pass("depth")


def frame() -> np.ndarray:
    rgb, nrm, z = shot(None, 16), shot(normal_mat, 1) * 2 - 1, shot(depth_mat, 1)[..., 0]
    ink = np.zeros(z.shape, bool)
    for dy, dx in ((0, 1), (1, 0)):
        n2, z2 = np.roll(nrm, (dy, dx), (0, 1)), np.roll(z, (dy, dx), (0, 1))
        z0 = np.roll(z, (-dy, -dx), (0, 1))
        ink |= (nrm * n2).sum(-1) < 0.72
        ink |= np.abs(z0 + z2 - 2 * z) > z * 0.006
    srgb = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * np.clip(rgb, 1e-6, None) ** (1 / 2.4) - 0.055)
    k = ink[..., None].astype(np.float32)
    return np.clip(srgb, 0, 1) * (1 - k) + np.array([20, 18, 31]) / 255 * k


if tiles:
    sheet = np.ones((rows * RY, cols * RX, 3), np.float32)
    for i, g in enumerate(groups):
        fit(g)
        r, c = divmod(i, cols)
        sheet[r * RY : (r + 1) * RY, c * RX : (c + 1) * RX] = frame()
else:
    aim(Vector((0, 0, max(PROPS[n.rstrip("!").partition("@")[0]].y[0] for n in names) * 0.4)), dist)
    sheet = frame()
h, wd = sheet.shape[:2]
im = bpy.data.images.new("o", wd, h, alpha=False)
buf = np.ones((h, wd, 4), np.float32)
buf[..., :3] = sheet[::-1]
im.pixels.foreach_set(buf.ravel())
im.filepath_raw, im.file_format = out, "PNG"
im.save()
