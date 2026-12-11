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


_SKIP = {"rna_type", "name_full", "session_uid", "is_evaluated", "original", "users", "is_runtime_data",
         "select", "location", "width", "height", "is_editmode", "tag", "preview"}


def _props(h, struct, depth=1):
    """Every editable plain property of struct (and, to `depth`, of nested settings structs),
    so a setting nobody listed here explicitly still counts as a change."""
    if struct is None:
        return
    for p in struct.bl_rna.properties:
        k = p.identifier
        if k in _SKIP:
            continue
        try:
            v = getattr(struct, k)
        except Exception:
            continue
        if p.type in ("BOOLEAN", "INT", "FLOAT", "STRING", "ENUM"):
            if p.is_readonly and p.type != "ENUM":
                continue
            h.add(k, v if not hasattr(v, "__len__") or isinstance(v, str) else list(v)
                  if not isinstance(v, set) else sorted(v))
        elif p.type == "POINTER" and depth > 0 and v is not None and not isinstance(v, bpy.types.ID):
            h.add(k)
            _props(h, v, depth - 1)


def _nodes(h, nt):
    """A node tree: node types, settings, unlinked input values, links, animation."""
    if nt is None:
        return
    for n in sorted(nt.nodes, key=lambda n: n.name):
        h.add(n.name, n.bl_idname)
        _props(h, n, depth=0)
        for sk in n.inputs:
            if not sk.is_linked and hasattr(sk, "default_value"):
                v = sk.default_value
                h.add(sk.identifier, v if isinstance(v, (str, int, float, bool)) else list(v))
    h.add(sorted((l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier)
                 for l in nt.links))
    _anim(h, nt)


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


def _faces(mesh):
    """The faces as vertex loops, independent of the order they are stored in: Blender's primitives
    (the UV sphere of a Dot) do not always store their faces in the same order from run to run.
    Each face starts at its smallest vertex index (keeping its winding); the faces are then sorted."""
    n = len(mesh.polygons)
    starts, totals = [0] * n, [0] * n
    mesh.polygons.foreach_get("loop_start", starts)
    mesh.polygons.foreach_get("loop_total", totals)
    idx = [0] * len(mesh.loops)
    mesh.loops.foreach_get("vertex_index", idx)
    faces = []
    for s, t in zip(starts, totals):
        f = idx[s:s + t]
        k = f.index(min(f))
        faces.append(tuple(f[k:] + f[:k]))
    return sorted(faces)


def _geometry(h, data):
    if isinstance(data, bpy.types.Mesh):
        h.add("mesh")
        h.floats(data.vertices, "co", 3)
        h.add(len(data.polygons))
        h.add(_faces(data))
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
        h.add("light")
        _props(h, data)
        _anim(h, data)


def _material(h, mat):
    h.add("mat", mat.name)
    _props(h, mat, depth=0)
    _nodes(h, mat.node_tree)
    _anim(h, mat)


def scene_fingerprint(scene, extra=()):
    """Hex digest for the scene as it will render. extra: anything else that changes the output."""
    h = _H()
    h.add("v2", bpy.app.version_string, list(extra))
    r = scene.render
    h.add(r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps, r.fps_base,
          scene.frame_start, scene.frame_end, r.film_transparent,
          scene.view_settings.view_transform, scene.view_settings.look,
          scene.view_settings.exposure, scene.view_settings.gamma)
    for name, struct in (("eevee", scene.eevee), ("view", scene.view_settings),
                         ("cycles", getattr(scene, "cycles", None) if r.engine == "CYCLES" else None)):
        h.add(name)
        _props(h, struct)
    h.add("compositing", r.use_compositing)
    if r.use_compositing:
        _nodes(h, getattr(scene, "compositing_node_group", None) or getattr(scene, "node_tree", None))
    h.add(_name(scene.camera))
    if scene.world:
        h.add("world")
        _nodes(h, scene.world.node_tree)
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
