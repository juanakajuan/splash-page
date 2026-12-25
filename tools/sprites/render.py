"""Blender side: parts -> one mesh -> one noise-free Cycles sample -> data passes as numpy arrays."""
import math, os
import numpy as np
import bpy
from mathutils import Matrix
import OpenImageIO as oiio

LIGHT_CAM = np.array([-0.34, 0.56, 0.76]); LIGHT_CAM /= np.linalg.norm(LIGHT_CAM)   # camera space: left, up, towards viewer


class Stage:
    def __init__(self, tmp, threads=2):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.sc = sc = bpy.context.scene
        self.tmp = tmp; os.makedirs(os.path.dirname(tmp), exist_ok=True)
        sc.render.engine = "CYCLES"
        c = sc.cycles; c.device = "CPU"; c.samples = 1; c.use_denoising = False; c.use_adaptive_sampling = False
        c.pixel_filter_type = "BOX"; c.filter_width = 0.01; c.max_bounces = 0; c.sample_clamp_direct = 0
        sc.render.threads_mode = "FIXED"; sc.render.threads = threads
        sc.render.film_transparent = True; sc.render.use_compositing = False; sc.render.use_sequencer = False
        sc.world = bpy.data.worlds.new("w"); sc.world.color = (0, 0, 0)
        vl = sc.view_layers[0]; vl.use_pass_z = True; vl.use_pass_normal = True
        for n in ("rest", "aux"):
            a = vl.aovs.add(); a.name = n; a.type = "COLOR"
        im = sc.render.image_settings
        if hasattr(im, "media_type"): im.media_type = "MULTI_LAYER_IMAGE"
        im.file_format = "OPEN_EXR_MULTILAYER"; im.color_depth = "32"; im.exr_codec = "NONE"
        self.mesh = bpy.data.meshes.new("m"); self.ob = bpy.data.objects.new("m", self.mesh); sc.collection.objects.link(self.ob)
        self.mesh.materials.append(self._material())
        self.cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(self.cam); sc.camera = self.cam
        sun = bpy.data.lights.new("sun", "SUN"); sun.energy = np.pi; sun.angle = 0
        self.sun = bpy.data.objects.new("sun", sun); sc.collection.objects.link(self.sun)

    def _material(self):
        m = bpy.data.materials.new("m"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial"); d = nt.nodes.new("ShaderNodeBsdfDiffuse")
        d.inputs["Color"].default_value = (1, 1, 1, 1); nt.links.new(d.outputs[0], out.inputs[0])
        def aov(name, sock):
            a = nt.nodes.new("ShaderNodeOutputAOV"); a.aov_name = name; nt.links.new(sock, a.inputs["Color"])
        at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "rest"; aov("rest", at.outputs["Vector"])
        pi = nt.nodes.new("ShaderNodeAttribute"); pi.attribute_name = "pid"
        ge = nt.nodes.new("ShaderNodeNewGeometry"); co = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(pi.outputs["Fac"], co.inputs[0]); nt.links.new(ge.outputs["Backfacing"], co.inputs[1]); aov("aux", co.outputs[0])
        return m

    def camera(self, M, ortho=None, fov=None, shift=(0, 0), light=LIGHT_CAM):
        """M: 4x4 camera-to-world, looking along -Z, up +Y."""
        self.cam.matrix_world = Matrix(M.tolist()); d = self.cam.data
        d.clip_start = 0.01; d.clip_end = 500
        if ortho: d.type = "ORTHO"; d.ortho_scale = ortho
        else: d.type = "PERSP"; d.sensor_fit = "HORIZONTAL"; d.angle = fov
        d.shift_x, d.shift_y = shift
        self.M = M; self.light = np.asarray(light, float) / np.linalg.norm(light)
        L = M[:3, :3] @ self.light
        z = L; x = np.cross([0, 1, 0.01], z); x /= np.linalg.norm(x); y = np.cross(z, x)
        S = np.eye(4); S[:3, 0] = x; S[:3, 1] = y; S[:3, 2] = z
        self.sun.matrix_world = Matrix(S.tolist())

    def load(self, parts):
        me = self.mesh; me.clear_geometry()
        nv = 0; Vs, Cs, loops, starts, pid, flat = [], [], [], [], [], []; nl = 0
        for i, p in enumerate(parts):
            Vs.append(p.V); Cs.append(p.C)
            for f in p.oriented():
                m, k = f.shape
                loops.append((f + nv).ravel()); starts.append(nl + np.arange(m) * k); nl += m * k
                pid.append(np.full(m, i + 1.0)); flat.append(np.full(m, p.flat))
            nv += len(p.V)
        V = np.vstack(Vs); C = np.vstack(Cs); L = np.concatenate(loops); ST = np.concatenate(starts)
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        me.loops.add(len(L)); me.loops.foreach_set("vertex_index", L.astype(np.int32))
        me.polygons.add(len(ST)); me.polygons.foreach_set("loop_start", ST.astype(np.int32))
        me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", C.astype(np.float32).ravel())
        me.attributes.new("pid", "FLOAT", "FACE").data.foreach_set("value", np.concatenate(pid).astype(np.float32))
        me.attributes.new("sharp_face", "BOOLEAN", "FACE").data.foreach_set("value", np.concatenate(flat))
        me.update(calc_edges=True)

    def box(self, parts, w, h, margin, step):
        """Pixels (x0, y0, x1, y1), from the top left, that hold the parts plus a margin. Orthographic cameras only. Edges are multiples of step."""
        V = (np.vstack([p.V for p in parts]) - self.M[:3, 3]) @ self.M[:3, :2] * (w / self.cam.data.ortho_scale) * (1, -1) + (w / 2, h / 2)
        x0, y0 = (int(v) // step * step for v in np.maximum(V.min(0) - margin, 0))
        x1, y1 = (-(-int(math.ceil(v)) // step) * step for v in np.clip(V.max(0) + margin, step, (w, h)))
        return min(x0, w - step), min(y0, h - step), x1, y1

    def render(self, parts, w, h, box=None):
        """box limits the render, and the arrays returned, to part of the frame."""
        self.load(parts)
        r = self.sc.render; r.use_border = r.use_crop_to_border = box is not None
        if box: r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = box[0] / w, box[2] / w, 1 - box[3] / h, 1 - box[1] / h
        r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
        r.filepath = self.tmp + ".exr"; r.use_file_extension = False
        bpy.ops.render.render(write_still=True)
        inp = oiio.ImageInput.open(r.filepath); out = {}
        s = 0
        while inp.seek_subimage(s, 0):
            sp = inp.spec(); px = np.asarray(inp.read_image(s, 0, 0, sp.nchannels, oiio.FLOAT)).reshape(sp.height, sp.width, sp.nchannels)
            for i, n in enumerate(sp.channelnames): out[n] = px[..., i]
            s += 1
        inp.close()
        os.remove(r.filepath)                             # up to 150 MB each, and every worker names its own
        def ch(layer, comps):
            ks = [next(k for k in out if k.endswith(f"{layer}.{c}")) for c in comps]
            return np.stack([out[k] for k in ks], -1)
        aux = ch("aux", "RGB"); pid = np.rint(aux[..., 0]).astype(int)
        N = ch("Normal", "XYZ") @ self.M[:3, :3]
        z = next(v for k, v in out.items() if k.endswith("Depth.Z") or k.endswith("Depth.V"))
        lit = next(v for k, v in out.items() if k.endswith("Combined.R"))
        return dict(pid=pid, back=aux[..., 1] > 0.5, rest=ch("rest", "RGB"), n=N, z=np.where(pid > 0, z, 1e3), lit=lit, light=self.light)
