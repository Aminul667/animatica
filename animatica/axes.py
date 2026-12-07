"""Coordinate axes, reusable across calculus, linear algebra, statistics...

    ax = Axes(x_range=(-1, 5, 1), y_range=(-1, 3, 1), numbers=True, labels=("x", "y"))
    ax.c2p(2, 1)        -> world position of the point (2, 1)

2D axes stand upright in the XZ plane (what the default camera looks at).
ThreeDAxes map (x, y, z) -> world (X, Y, Z), with Z up.
Coordinate 0 sits at the axes' root, so ax.move_to(...) moves the whole coordinate system.
"""
import math

import bpy
from mathutils import Vector

from .geometry import rod, cone
from .materials import make
from .mob import Mob
from .keys import key
from .tex import Tex
from .theme import DEFAULT


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


class Axes(Mob):
    dims = 2

    def __init__(self, x_range=(-1, 5, 1), y_range=(-1, 3, 1), z_range=(-1, 3, 1),
                 x_length=None, y_length=None, z_length=None,
                 ticks=True, numbers=False, labels=None, tips=True,
                 number_size=None, label_size=None, number_format="{:g}",
                 color=None, colors=None, number_color=None, label_color=None,
                 grid=False, grid_major=True, grid_minor=True, grid_divisions=4,
                 grid_color=None, grid_minor_color=None,
                 stroke=None, theme=DEFAULT, camera=None):
        """color: every axis; colors: one per axis, e.g. ("#E57373", "#81C784") (overrides color).
        number_color / label_color: default to the theme's number colour / each axis' colour.
        number_size / label_size: text heights; default to theme.number_size / theme.label_size.
        grid: draw a grid inside the axis ranges; grid_major / grid_minor switch the two line sets;
        grid_divisions: minor lines per major step."""
        super().__init__("Axes")
        self.theme = theme
        self.ranges = [tuple(x_range), tuple(y_range), tuple(z_range)][: self.dims]
        lengths = [x_length, y_length, z_length][: self.dims]
        self.units = [(L if L else r[1] - r[0]) / (r[1] - r[0]) for r, L in zip(self.ranges, lengths)]
        self.color = color or theme.axis
        self.axis_colors = [(colors[i] if colors and i < len(colors) else self.color) for i in range(self.dims)]
        stroke = stroke or theme.stroke
        number_size = number_size or theme.number_size
        label_size = label_size or theme.label_size
        mats = [make(f"Axis{i}", c, look=theme.look) for i, c in enumerate(self.axis_colors)]
        if self.dims == 3 and camera is None:
            camera = bpy.context.scene.camera                        # 3D text faces the scene camera
        cross = [_clamp(0, r[0], r[1]) for r in self.ranges]      # where the axes meet
        self.cross = cross

        self.grid = None
        if grid:
            self.grid = Grid(self, major=grid_major, minor=grid_minor, divisions=grid_divisions,
                             color=grid_color, minor_color=grid_minor_color, theme=theme)
            self.adopt(self.grid)

        self.lines, self.tips, self.ticks, self.numbers, self.labels = [], [], [], [], []
        for i, (lo, hi, step) in enumerate(self.ranges):
            mat = mats[i]
            a, b = list(cross), list(cross)
            a[i], b[i] = lo, hi
            pa, pb = Vector(self.c2l(*a)), Vector(self.c2l(*b))
            direction = (pb - pa).normalized()
            style = theme.tip if tips else "none"
            tip_objs, inset = self._tip(i, style, pb, direction, stroke)
            self.lines.append(self._add(rod(f"Axis{i}", pa, pb - direction * inset, stroke), mat))
            for o in tip_objs:
                self.tips.append(self._add(o, mat))
            if not (ticks and step):
                continue
            side = self._tick_dir(i)
            t = math.ceil(lo / step - 1e-9) * step              # first multiple of step >= lo
            while t <= hi - step * 0.25 + 1e-9:
                if abs(t - cross[i]) > 1e-9:
                    p = list(cross)
                    p[i] = t
                    c = Vector(self.c2l(*p))
                    tick = self._add(rod("Tick", c - side * 0.06, c + side * 0.06, stroke * 0.75), mat)
                    frac = (t - lo) / (hi - lo)
                    self.ticks.append((tick, frac))
                    if numbers:
                        n = Tex(self._number_tex(t, number_format), height=number_size,
                                color=number_color or theme.number_color or self.axis_colors[i], theme=theme)
                        n.root.location = c + self._number_offset(i, n)
                        if camera and self.dims == 3:
                            n.face_camera(camera)
                        self.adopt(n)
                        self.numbers.append((n, frac))
                t += step
        for i, text in enumerate(labels or []):
            if i >= self.dims or not text:
                continue
            p = list(cross)
            p[i] = self.ranges[i][1]
            lab = Tex(text, height=label_size, color=label_color or self.axis_colors[i], theme=theme)
            lab.root.location = Vector(self.c2l(*p)) + self._label_offset(i, lab)
            if camera and self.dims == 3:
                lab.face_camera(camera)
            self.adopt(lab)
            self.labels.append(lab)

    # ------------------------------------------------------------ styling
    def _number_tex(self, t, fmt):
        s = fmt.format(t)
        if not self.theme.number_italic:
            return s
        sign = "-" if s.startswith("-") else ""
        return sign + r"\mathit{" + s.lstrip("-") + "}"

    def _tip(self, i, style, end, d, stroke):
        """Build the tip at the axis end. Returns (objects, how far the line stops short of end).
        Every tip object has its origin at its anchor, so scaling it from 0 'grows' it in."""
        if style == "triangle":
            L = stroke * 9
            return [cone(f"Tip{i}", end, d, stroke * 3.6, L)], L
        if style == "slim":
            L = stroke * 15
            return [cone(f"Tip{i}", end, d, stroke * 2.4, L)], L * 0.85
        if style == "chevron":
            side = self._tick_dir(i)
            L = stroke * 11
            wings = []
            for s in (1, -1):
                back = (-d * math.cos(math.radians(35)) + side * s * math.sin(math.radians(35))).normalized()
                wings.append(rod(f"Tip{i}", end, end + back * L, stroke * 0.9))
            return wings, stroke * 0.5
        if style == "dot":
            bpy.ops.mesh.primitive_uv_sphere_add(radius=stroke * 2.6, segments=24, ring_count=12, location=end)
            bpy.ops.object.shade_smooth()
            return [bpy.context.active_object], 0.0
        return [], 0.0                                           # "none"

    # ------------------------------------------------------------ layout rules
    def _world_axis(self, i):
        return (0, 2)[i] if self.dims == 2 else i

    def _tick_dir(self, i):
        return Vector((1, 0, 0)) if self._world_axis(i) == 2 else Vector((0, 0, 1))

    GAP = 0.1   # space between a tick/tip and its text, independent of the text size

    def _number_offset(self, i, tex):
        """Numbers sit below horizontal axes and left of vertical ones, spaced by their own size."""
        if self._world_axis(i) == 2:
            return Vector((-(0.06 + self.GAP + tex.width / 2), 0, 0))
        return Vector((0, 0, -(0.06 + self.GAP + tex.height / 2)))

    def _label_offset(self, i, tex):
        """Labels sit just past the arrow tip, spaced by their own size."""
        w = self._world_axis(i)
        half = tex.height / 2 if w == 2 else tex.width / 2
        d = Vector((0, 0, 0))
        d[w] = self.GAP + half
        return d

    # ------------------------------------------------------------ coordinates
    def c2l(self, x=0, y=0, z=0):
        """Coordinates -> position relative to the axes' root."""
        if self.dims == 2:
            return (x * self.units[0], 0.0, y * self.units[1])
        return (x * self.units[0], y * self.units[1], z * self.units[2])

    def c2p(self, x=0, y=0, z=0):
        """Coordinates -> world position (follows the axes wherever they are moved)."""
        bpy.context.view_layer.update()
        return self.root.matrix_world @ Vector(self.c2l(x, y, z))

    # ------------------------------------------------------------ Create: grow lines, tick as they pass
    def create(self, f0, f1, ease):
        span = f1 - f0
        grow_end = f0 + round(span * 0.65)
        if self.grid:
            self.grid.create(f0, f0 + round(span * 0.75), ease)
        self._visible(f0, True, self.lines + self.tips)
        for ln in self.lines:
            key(ln, "scale", f0, (1, 1, 0.001), ease)
            key(ln, "scale", grow_end, (1, 1, 1), ease)
        for tp in self.tips:
            key(tp, "scale", grow_end - 3, (0.001,) * 3, "linear")
            key(tp, "scale", grow_end, (1, 1, 1), ease)
        for tick, frac in self.ticks:
            f = f0 + round(frac * (grow_end - f0))
            self._visible(f, True, [tick])
            key(tick, "scale", f, (1, 1, 0.001), ease)
            key(tick, "scale", f + 4, (1, 1, 1), ease)
        for n, frac in self.numbers:
            f = f0 + round(frac * (grow_end - f0))
            n._visible(f, True)
            n._fade(f, 0.0)
            n._fade(f + 6, 1.0, ease=ease)
        for lab in self.labels:
            lab._visible(grow_end, True)
            lab._fade(grow_end, 0.0)
            lab._fade(f1, 1.0, ease=ease)
        self._alpha = 1.0


class ThreeDAxes(Axes):
    dims = 3


class Grid(Mob):
    """Grid lines inside the axis ranges: in the axes' plane for 2D axes, on the floor (z = 0)
    for ThreeDAxes. Usually made with Axes(grid=True); also usable on its own: Grid(ax).
    Lines are curves (not rigid rods) so later they can be bent or transformed."""

    def __init__(self, axes, major=True, minor=True, divisions=4, color=None, minor_color=None, theme=DEFAULT):
        super().__init__("Grid")
        self.root.parent = axes.root
        self.axes = axes
        stroke = theme.stroke
        mat_major = make("GridMajor", color or theme.grid, look=theme.look)
        mat_minor = make("GridMinor", minor_color or theme.grid_minor, look=theme.look)
        (x0, x1, xs), (y0, y1, ys) = axes.ranges[0], axes.ranges[1]
        cx, cy = axes.cross[0], axes.cross[1]
        # 2D: slightly behind the axes (camera looks along +Y); 3D: just under the floor
        nudge = Vector((0, 0.01, 0)) if axes.dims == 2 else Vector((0, 0, -0.004))
        self.lines = []      # (object, curve data, distance from centre 0..1)

        def values(lo, hi, step, skip_major):
            out = []
            v = math.ceil(lo / step - 1e-9) * step
            while v <= hi + 1e-9:
                on_major = abs(v / (step * divisions) - round(v / (step * divisions))) < 1e-6
                if not (skip_major and on_major):
                    out.append(v)
                v += step
            return out

        sets = []
        if major:
            sets.append((xs, ys, mat_major, stroke * 0.55, False))
        if minor and divisions > 1:
            sets.append((xs / divisions, ys / divisions, mat_minor, stroke * 0.35, major))
        for sx, sy, mat, width, skip in sets:
            for x in values(x0, x1, sx, skip):
                if abs(x - cx) > 1e-9:
                    self._line(axes.c2l(x, y0), axes.c2l(x, y1), width, mat, nudge, abs(x - cx) / max(x1 - x0, 1e-9))
            for y in values(y0, y1, sy, skip):
                if abs(y - cy) > 1e-9:
                    self._line(axes.c2l(x0, y), axes.c2l(x1, y), width, mat, nudge, abs(y - cy) / max(y1 - y0, 1e-9))

    def _line(self, a, b, width, mat, nudge, dist):
        cu = bpy.data.curves.new("GridLine", "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = width
        cu.bevel_resolution = 2
        sp = cu.splines.new("POLY")
        sp.points.add(1)
        sp.points[0].co = (*(Vector(a) + nudge), 1)
        sp.points[1].co = (*(Vector(b) + nudge), 1)
        ob = bpy.data.objects.new("GridLine", cu)
        bpy.context.scene.collection.objects.link(ob)
        self._add(ob, mat)
        self.lines.append((ob, cu, dist))

    def create(self, f0, f1, ease):
        """Lines grow out from their middles, sweeping outward from the axes."""
        span = f1 - f0
        for ob, cu, dist in self.lines:
            s = f0 + round(dist * span * 0.45)
            e = max(s + 2, s + round(span * 0.55))
            self._visible(s, True, [ob])
            key(cu, "bevel_factor_start", s, 0.5, ease)
            key(cu, "bevel_factor_end", s, 0.5, ease)
            key(cu, "bevel_factor_start", e, 0.0, ease)
            key(cu, "bevel_factor_end", e, 1.0, ease)
