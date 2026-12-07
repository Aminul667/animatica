"""Surfaces z = f(x, y) on ThreeDAxes: a translucent glowing skin with glowing mesh lines.

    s = ax.surface(lambda x, y: math.sin(x) * math.cos(y))
    self.play(Create(s), duration=3)          # rises out of the floor while the skin fades in

The skin brightens where it turns away from the camera (its silhouette), so the shape reads
without lamps. Parts outside the z range or where f is undefined are left out.
"""
import math

import bpy

from .keys import key
from .materials import alpha_socket, make
from .mob import Mob
from .theme import rgba


def _skin_material(name, color, theme, opacity):
    """Emission-only, translucent; brighter at grazing angles (Layer Weight 'Facing')."""
    m = make(name, color, look=theme.look, glow=theme.surface_glow, alpha=opacity)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = theme.surface_glow * 0.35
    mr.inputs["To Max"].default_value = theme.surface_glow * 1.6
    nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])
    nt.links.new(mr.outputs[0], b.inputs["Emission Strength"])
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    m.use_backface_culling = False
    return m


class Surface(Mob):
    def __init__(self, axes, fn, x_range=None, y_range=None, resolution=(48, 48), color=None, opacity=0.35,
                 wire=True, wire_every=4, theme=None, name="Surface"):
        super().__init__(name)
        th = theme or axes.theme
        self.root.parent = axes.root
        self.axes = axes
        self.color = color or axes.next_color()
        self.opacity = opacity
        x0, x1 = (x_range or axes.ranges[0])[:2]
        y0, y1 = (y_range or axes.ranges[1])[:2]
        z0, z1 = axes.ranges[2][:2]
        nx, ny = resolution
        grid = []                                   # grid[i][j] = local position or None
        for i in range(nx + 1):
            row = []
            x = x0 + (x1 - x0) * i / nx
            for j in range(ny + 1):
                y = y0 + (y1 - y0) * j / ny
                try:
                    z = float(fn(x, y))
                except (ValueError, ZeroDivisionError, OverflowError):
                    z = None
                ok = z is not None and math.isfinite(z) and z0 - 1e-6 <= z <= z1 + 1e-6
                row.append(axes.c2l(x, y, z) if ok else None)
            grid.append(row)

        # skin: one quad per grid cell whose four corners are all valid
        verts, index, faces = [], {}, []
        for i in range(nx):
            for j in range(ny):
                quad = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                if all(grid[a][b] is not None for a, b in quad):
                    for q in quad:
                        if q not in index:
                            index[q] = len(verts)
                            verts.append(grid[q[0]][q[1]])
                    faces.append([index[q] for q in quad])
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        me.update()
        for poly in me.polygons:
            poly.use_smooth = True
        self.skin = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(self.skin)
        self.skin_mat = _skin_material(name, self.color, th, opacity)
        self._add(self.skin, self.skin_mat)

        # mesh lines along x and y, every `wire_every` samples, broken where the surface is missing
        self.wire = None
        if wire:
            cu = bpy.data.curves.new(name + "Wire", "CURVE")
            cu.dimensions = "3D"
            cu.bevel_depth = th.stroke * 0.55
            cu.bevel_resolution = 2
            lines = [[grid[i][j] for j in range(ny + 1)] for i in range(0, nx + 1, wire_every)]
            lines += [[grid[i][j] for i in range(nx + 1)] for j in range(0, ny + 1, wire_every)]
            for line in lines:
                run = []
                for p in line + [None]:
                    if p is None:
                        if len(run) > 1:
                            sp = cu.splines.new("POLY")
                            sp.points.add(len(run) - 1)
                            for pt, co in zip(sp.points, run):
                                pt.co = (*co, 1.0)
                        run = []
                    else:
                        run.append(p)
            self.wire = bpy.data.objects.new(name + "Wire", cu)
            bpy.context.scene.collection.objects.link(self.wire)
            self.wire_mat = make(name + "Wire", self.color, look=th.look, glow=th.plot_glow * 0.7)
            self._add(self.wire, self.wire_mat)

    def create(self, f0, f1, ease):
        """Rises out of the axes' floor (z = 0) while the skin fades in to its opacity."""
        parts = [self.skin] + ([self.wire] if self.wire else [])
        self._visible(f0, True, parts)
        key(self.root, "scale", f0, (1, 1, 0.001), ease)
        key(self.root, "scale", f1, (1, 1, 1), ease)
        key(alpha_socket(self.skin_mat), "default_value", f0, 0.0, ease)
        key(alpha_socket(self.skin_mat), "default_value", f1, self.opacity, ease)
        if self.wire:
            key(alpha_socket(self.wire_mat), "default_value", f0, 0.0, ease)
            key(alpha_socket(self.wire_mat), "default_value", f0 + max(1, (f1 - f0) // 3), 1.0, ease)
        self._alpha = 1.0

    def _fade(self, frame, value, mats=None, ease="smooth"):
        """Fades keep the skin translucent: value 1 means the skin's own opacity."""
        if mats is not None:
            return super()._fade(frame, value, mats, ease)
        key(alpha_socket(self.skin_mat), "default_value", frame, value * self.opacity, ease)
        if self.wire:
            key(alpha_socket(self.wire_mat), "default_value", frame, value, ease)
        self._alpha = value

    def alpha_now(self):
        return 1.0 if self._alpha is None else self._alpha
