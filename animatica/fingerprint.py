"""A fingerprint of everything that decides how a built scene renders: objects, keyframes, drivers,
geometry, materials, camera, lights, world and render settings. Same fingerprint = same pictures,
so the `animatica` command can skip a render whose output already exists.

Floats are rounded (6 decimals) so harmless floating-point noise does not count as a change.
Names of datablocks are left out where Blender may number them differently (.001, .002)."""
import hashlib

import bpy

from .keys import fcurves


class _H:
    def __init__(self):
        self.h = hashlib.sha256()

    def add(self, *values):
        for v in values:
            if isinstance(v, float):
                v = round(v, 6)
                v = 0.0 if v == 0 else v              # -0.0 == 0.0
            elif hasattr(v, "__len__") and not isinstance(v, str):
                self.add(*list(v))
                continue
            self.h.update(repr(v).encode())
            self.h.update(b"|")

    def floats(self, coll, attr, size):
        """Fast path for big arrays (mesh vertices)."""
        n = len(coll)
        buf = [0.0] * (n * size)
        if n:
            coll.foreach_get(attr, buf)
        self.add(n, [round(x, 5) for x in buf])


def _anim(h, id_data):
    if id_data is None:
        return
    for fc in sorted(fcurves(id_data), key=lambda f: (f.data_path, f.array_index)):
        h.add("fc", fc.data_path, fc.array_index, fc.extrapolation)
        for k in fc.keyframe_points:
            h.add(tuple(k.co), k.interpolation, k.easing, tuple(k.handle_left), tuple(k.handle_right))
    ad = getattr(id_data, "animation_data", None)
    if ad:
        for d in sorted(ad.drivers, key=lambda f: (f.data_path, f.array_index)):
            dr = d.driver
            h.add("drv", d.data_path, d.array_index, dr.type, dr.expression)
            for v in dr.variables:
                h.add(v.name, v.type, [(_name(t.id), t.data_path, t.transform_type) for t in v.targets])


def _name(idb):
    return getattr(idb, "name", None)


def _geometry(h, data):
    if isinstance(data, bpy.types.Mesh):
        h.add("mesh")
        h.floats(data.vertices, "co", 3)
        h.add(len(data.polygons))
        h.floats(data.loops, "vertex_index", 1)
    elif isinstance(data, bpy.types.Curve):
        h.add("curve", data.dimensions, data.bevel_depth, data.bevel_resolution, data.extrude,
              data.bevel_factor_start, data.bevel_factor_end, data.fill_mode, data.resolution_u)
        for sp in data.splines:
            h.add(sp.type, sp.use_cyclic_u, [tuple(p.co) for p in sp.points],
                  [(tuple(p.co), tuple(p.handle_left), tuple(p.handle_right)) for p in sp.bezier_points])
        _anim(h, data)
    elif isinstance(data, bpy.types.Camera):
        h.add("camera", data.type, data.lens, data.ortho_scale, data.sensor_width, data.sensor_fit,
              data.clip_start, data.clip_end, data.shift_x, data.shift_y)
        _anim(h, data)
    elif isinstance(data, bpy.types.Light):
        h.add("light", data.type, data.energy, tuple(data.color), getattr(data, "angle", None))
        _anim(h, data)


def _material(h, mat):
    h.add("mat", mat.name, getattr(mat, "surface_render_method", None), getattr(mat, "blend_method", None))
    nt = mat.node_tree
    if nt is None:
        return
    for n in sorted(nt.nodes, key=lambda n: n.name):
        h.add(n.name, n.bl_idname, getattr(n, "attribute_name", None))
        for s in n.inputs:
            if not s.is_linked and hasattr(s, "default_value"):
                h.add(s.identifier, s.default_value)
    h.add(sorted((l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier)
                 for l in nt.links))
    _anim(h, nt)
    _anim(h, mat)


def scene_fingerprint(scene, extra=()):
    """Hex digest for the scene as it will render. extra: anything else that changes the output."""
    h = _H()
    h.add("v1", bpy.app.version_string, list(extra))
    r = scene.render
    h.add(r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps, r.fps_base,
          scene.frame_start, scene.frame_end, r.film_transparent,
          scene.view_settings.view_transform, scene.view_settings.look,
          scene.view_settings.exposure, scene.view_settings.gamma)
    h.add(scene.eevee.taa_render_samples)
    if r.engine == "CYCLES":
        h.add(scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device)
    h.add(_name(scene.camera))
    if scene.world and scene.world.node_tree:
        h.add("world")
        for n in scene.world.node_tree.nodes:
            for s in n.inputs:
                if hasattr(s, "default_value"):
                    h.add(s.identifier, s.default_value)
    mats = set()
    for o in sorted(scene.objects, key=lambda o: o.name):
        h.add("obj", o.name, o.type, _name(o.parent), o.parent_type, [list(r) for r in o.matrix_basis],
              [list(r) for r in o.matrix_parent_inverse], o.rotation_mode, o.hide_render,
              [(k, o[k]) for k in sorted(o.keys()) if isinstance(o[k], (int, float, str))])
        for c in o.constraints:
            h.add("con", c.type, c.mute, c.influence, _name(getattr(c, "target", None)),
                  getattr(c, "track_axis", None), getattr(c, "up_axis", None))
        _anim(h, o)
        if o.data is not None:
            _geometry(h, o.data)
        for slot in o.material_slots:
            h.add("slot", _name(slot.material), slot.link)
            if slot.material:
                mats.add(slot.material)
    for m in sorted(mats, key=lambda m: m.name):
        _material(h, m)
    return h.h.hexdigest()
