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
                 stroke=None, theme=DEFAULT, camera=None, floor=None):
        """color: every axis; colors: one per axis, e.g. ("#E57373", "#81C784") (overrides color).
        number_color / label_color: default to the theme's number colour / each axis' colour.
        number_size / label_size: text heights; default to theme.number_size / theme.label_size.
        grid: draw a grid inside the axis ranges; grid_major / grid_minor switch the two line sets;
        grid_divisions: minor lines per major step.
        floor: ThreeDAxes only, a dark glossy floor under the axes (default: theme.floor)."""
        super().__init__("Axes")
        self.theme = theme
        self.ranges = [tuple(x_range), tuple(y_range), tuple(z_range)][: self.dims]
        lengths = [x_length, y_length, z_length][: self.dims]
        self.units = [(L if L else r[1] - r[0]) / (r[1] - r[0]) for r, L in zip(self.ranges, lengths)]
        self.color = color or theme.axis
        self.axis_colors = [(colors[i] if colors and i < len(colors) else self.color) for i in range(self.dims)]
        stroke = stroke or theme.stroke
        big = theme.text_3d if self.dims == 3 else 1.0           # 3D is seen from further away
        number_size = number_size or theme.number_size * big
        label_size = label_size or theme.label_size * (theme.label_3d if self.dims == 3 else 1.0)
        mats = [make(f"Axis{i}", c, look=theme.look, glow=theme.axis_glow) for i, c in enumerate(self.axis_colors)]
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
            end = hi + 1e-9 if (self.dims == 1 and not tips) else hi - step * 0.25 + 1e-9   # the tip's place
            while t <= end:
                if self.dims == 1 or abs(t - cross[i]) > 1e-9:     # a number line marks 0 too
                    p = list(cross)
                    p[i] = t
                    c = Vector(self.c2l(*p))
                    tick = self._add(rod("Tick", c - side * 0.06, c + side * 0.06, stroke * 0.75), mat)
                    frac = (t - lo) / (hi - lo)
                    self.ticks.append((tick, frac))
                    if numbers:
                        n = Tex(self._number_tex(t, number_format), height=number_size, size_by="line",
                                color=number_color or theme.number_color or self.axis_colors[i], theme=theme.graph)
                        n.root.location = c + self._number_offset(i, n)
                        if camera and self.dims == 3:
                            n.face_camera(camera, priority=1)
                        self.adopt(n)
                        self.numbers.append((n, frac))
                t += step
        for i, text in enumerate(labels or []):
            if i >= self.dims or not text:
                continue
            p = list(cross)
            p[i] = self.ranges[i][1]
            lab = Tex(text, height=label_size, color=label_color or self.axis_colors[i], theme=theme.graph,
                      size_by="line")
            lab.root.location = Vector(self.c2l(*p)) + self._label_offset(i, lab)
            if camera and self.dims == 3:
                lab.face_camera(camera, priority=3)
            self.adopt(lab)
            self.labels.append(lab)
        self.floor = None
        if self.dims == 3 and (theme.floor if floor is None else floor):
            from .effects import floor as make_floor
            z0 = min(self.ranges[2][0], 0) * self.units[2]
            self.floor = make_floor(z=z0 - 0.012)
            self.floor.parent = self.root          # moves with the axes; visible from the start

    # ------------------------------------------------------------ styling
    def _number_tex(self, t, fmt):
        s = fmt.format(t)
        if not self.theme.number_italic:
            return s
        sign = "-" if s.startswith("-") else ""
        # \textit, not \mathit: some maths fonts (newtxsf, used with font="sans") keep \mathit digits upright
        return sign + r"\textit{" + s.lstrip("-") + "}"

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
        """Numbers sit below horizontal axes and left of vertical ones, spaced by their own size.
        3D: numbers of x and y lie beside their axis on the floor (x: towards -y, y: towards -x)."""
        if self.dims == 3 and i < 2:
            side = self.GAP + 0.06 + max(tex.width, tex.height) / 2
            lift = tex.height / 2 + 0.01
            return Vector((0, -side, lift)) if i == 0 else Vector((-side, 0, lift))
        if self._world_axis(i) == 2:
            return Vector((-(0.06 + self.GAP + tex.width / 2), 0, 0))
        return Vector((0, 0, -(0.06 + self.GAP + tex.height / 2)))

    def _label_offset(self, i, tex):
        """Labels sit just past the arrow tip, spaced by their own size."""
        w = self._world_axis(i)
        half = tex.height / 2 if w == 2 else tex.width / 2
        d = Vector((0, 0, 0))
        d[w] = self.GAP + half
        if self.dims == 3 and w != 2:
            d.z = tex.height / 2 + 0.01        # x and y labels sit on the floor, not in it
        return d

    # ------------------------------------------------------------ curves
    def plot(self, fn, x_range=None, color=None, stroke=None, samples=400, morph=False):
        """Graph of y = fn(x) (for ThreeDAxes: in the x-z plane). Returns a Graph; play Create(g).
        morph=True: a graph MorphTo can reshape (see plot.py)."""
        from .plot import plot
        return plot(self, fn, x_range, color, stroke, samples, morph)

    def plot_parametric(self, fn, t_range=(0, 1), color=None, stroke=None, samples=400):
        """Curve fn(t) -> (x, y) or (x, y, z) in axis coordinates."""
        from .plot import plot_parametric
        return plot_parametric(self, fn, t_range, color, stroke, samples)

    def surface(self, fn, x_range=None, y_range=None, resolution=(48, 48), color=None, opacity=0.35,
                wire=True, wire_every=4):
        """ThreeDAxes: the surface z = fn(x, y). Returns a Surface; play Create(s) to raise it."""
        from .surface import Surface
        return Surface(self, fn, x_range, y_range, resolution, color, opacity, wire, wire_every)

    # ------------------------------------------------------------ filled regions (2D)
    def area(self, fn, a, b, color=None, opacity=0.35):
        """The region under y = fn(x) from a to b. Play Create(area) to rise it out of the axis."""
        from .regions import Area
        return Area(self, fn, a, b, color=color, opacity=opacity)

    def riemann(self, fn, a, b, n, side="right", color=None, opacity=0.35, stroke=None):
        """n rectangles approximating the area under fn on [a, b] (default colour: the theme's highlight).
        .total is their area. Create grows them; Refine(r, ax.riemann(..., n=more)) splits them."""
        from .regions import Riemann
        return Riemann(self, fn, a, b, n, side=side, color=color, opacity=opacity, stroke=stroke)

    def polygon(self, points, color=None, opacity=0.35, stroke=None):
        """Filled polygon through points given in axis coordinates. Create unfolds it from its
        first edge."""
        from .regions import Polygon
        pts = [(self.c2l(x, y)[0], self.c2l(x, y)[2]) for x, y in points]
        return Polygon(pts, color or self.next_color(), self.theme, opacity=opacity, stroke=stroke,
                       parent=self.root)

    # ------------------------------------------------------------ points and arrows
    def next_color(self):
        """The next accent colour for something drawn on these axes (curves, dots, vectors)."""
        n = getattr(self, "_plots", 0)
        self._plots = n + 1
        return self.theme.color(1 + n)

    def _extras(self):
        flat = self.dims < 3
        return dict(theme=self.theme, parent=self.root, flat=flat,
                    camera=None if flat else bpy.context.scene.camera)

    def _front(self, p):
        """2D: just in front of the grid and axes; 3D: as is."""
        v = Vector(p)
        if self.dims < 3:
            v.y -= 0.02
        return v

    def dot(self, x, y=0, z=0, label=None, color=None, radius=None, direction="ur", label_size=None):
        """A glowing point at (x, y[, z]), optionally labelled (LaTeX). Play Create(dot) to pop it in."""
        from .shapes import Dot
        big = self.theme.text_3d if self.dims == 3 else 1.0
        lbig = self.theme.label_3d if self.dims == 3 else 1.0
        d = Dot(self._front(self.c2l(x, y, z)), radius=(radius or 0.06) * big, color=color or self.next_color(),
                label=label, direction=direction, label_size=label_size or self.theme.label_size * 0.8 * lbig,
                **self._extras())
        d.axes = self                     # so ApplyMatrix knows its coordinates
        return d

    def vector(self, x, y, z=0, start=(0, 0, 0), label=None, color=None, direction="ur", label_size=None):
        """An arrow from start (default the origin) to (x, y[, z]). Play Create(v) to grow it."""
        from .lines import Vector
        lbig = self.theme.label_3d if self.dims == 3 else 1.0
        v = Vector(self._front(self.c2l(x, y, z)), start=self._front(self.c2l(*start)), color=color or self.next_color(),
                     label=label, direction=direction,
                     label_size=label_size or self.theme.label_size * 0.8 * lbig, **self._extras())
        v.axes = self
        return v

    def plane(self, step=1.0, extent=1.0, colors=("red", "gold", "blue"), axis_color=None, dim=0.75):
        """Grid lines that ApplyMatrix can move (2D axes), each keeping the colour of where it
        started. See linear.py."""
        from .linear import Plane
        return Plane(self, step=step, extent=extent, colors=colors, axis_color=axis_color, dim=dim,
                     theme=self.theme)

    def guides(self, x, y, z=0, color=None):
        """Dashed lines from the point to the axes (2D: down to x and across to y;
        3D: down to the floor, then to the x and y axes)."""
        from .shapes import DashedLine, Group
        kw = dict(color=color, theme=self.theme, parent=self.root)
        p = self._front(self.c2l(x, y, z))
        cx, cy = self.cross[0], self.cross[1]
        if self.dims == 2:
            lines = [DashedLine(p, self._front(self.c2l(x, cy)), **kw),
                     DashedLine(p, self._front(self.c2l(cx, y)), **kw)]
        else:
            cz = self.cross[2]
            base = Vector(self.c2l(x, y, cz))
            lines = ([DashedLine(p, base, **kw)] if abs(z - cz) > 1e-9 else []) + [
                DashedLine(base, Vector(self.c2l(x, cy, cz)), **kw),
                DashedLine(base, Vector(self.c2l(cx, y, cz)), **kw)]
        return Group(*lines, name="Guides", parent=self.root)

    # ------------------------------------------------------------ coordinates
    def c2l(self, x=0, y=0, z=0):
        """Coordinates -> position relative to the axes' root."""
        if self.dims == 1:
            return (x * self.units[0], 0.0, 0.0)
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


class NumberLine(Axes):
    """A single horizontal axis with every step ticked and numbered (0 included).
        line = NumberLine((0, 5, 1), length=8)
        d = line.dot(2)                    # a point on it; line.n2p(2.5) is the world position of 2.5
    Takes the other Axes options too (tips, number_format, color, number_size...)."""
    dims = 1

    def __init__(self, x_range=(0, 5, 1), length=None, numbers=True, tips=False, **kw):
        super().__init__(x_range=x_range, x_length=length, numbers=numbers, tips=tips, **kw)

    def n2p(self, x):
        """Number -> world position on the line."""
        return self.c2p(x)


class ThreeDAxes(Axes):
    dims = 3


def _reach(v, c, lo, hi):
    """How far v is from the crossing c, as a fraction of the range on its side (0 at c, 1 at the end)."""
    side = (hi - c) if v >= c else (c - lo)
    return abs(v - c) / side if side > 1e-9 else 0.0


class Grid(Mob):
    """Grid lines inside the axis ranges: in the axes' plane for 2D axes, on the floor (z = 0)
    for ThreeDAxes. Usually made with Axes(grid=True); also usable on its own: Grid(ax).
    Lines are curves (not rigid rods) so later they can be bent or transformed.
    at_axes: also draw the two lines the axes lie on (normally the axes cover them); needed when the
    axes stop short of the grid's edge or move away (e.g. shifting the origin)."""

    def __init__(self, axes, major=True, minor=True, divisions=4, color=None, minor_color=None, theme=DEFAULT,
                 at_axes=False):
        super().__init__("Grid")
        self.root.parent = axes.root
        self.axes = axes
        stroke = theme.stroke
        mat_major = make("GridMajor", color or theme.grid, look=theme.look, glow=theme.grid_glow)
        mat_minor = make("GridMinor", minor_color or theme.grid_minor, look=theme.look, glow=theme.grid_minor_glow)
        (x0, x1, xs), (y0, y1, ys) = axes.ranges[0], axes.ranges[1]
        cx, cy = axes.cross[0], axes.cross[1]
        # 2D: slightly behind the axes (camera looks along +Y); 3D: just under the floor
        nudge = Vector((0, 0.01, 0)) if axes.dims == 2 else Vector((0, 0, -0.004))
        self.lines = []      # (object, curve data, reach 0..1, where it crosses the axis 0..1)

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
                if at_axes or abs(x - cx) > 1e-9:
                    self._line(axes.c2l(x, y0), axes.c2l(x, y1), width, mat, nudge, _reach(x, cx, x0, x1),
                               (cy - y0) / max(y1 - y0, 1e-9))
            for y in values(y0, y1, sy, skip):
                if at_axes or abs(y - cy) > 1e-9:
                    self._line(axes.c2l(x0, y), axes.c2l(x1, y), width, mat, nudge, _reach(y, cy, y0, y1),
                               (cx - x0) / max(x1 - x0, 1e-9))

    def _line(self, a, b, width, mat, nudge, reach, frac=0.5):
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
        self.lines.append((ob, cu, reach, frac))

    def create(self, f0, f1, ease):
        """The grid expands out of the axes as one rectangle: every line spans the rectangle's
        current width and appears when the rectangle's edge reaches it."""
        span = f1 - f0

        def edge_time(reach):                 # when the eased edge has travelled `reach` (0..1)
            if ease == "linear":
                return reach
            lo, hi = 0.0, 1.0                 # smooth ease ~ smoothstep: invert 3u^2 - 2u^3
            for _ in range(30):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if 3 * mid * mid - 2 * mid ** 3 < reach else (lo, mid)
            return lo

        for ob, cu, reach, frac in self.lines:
            s = f0 + round(edge_time(reach) * span)
            self._visible(s, True, [ob])
            key(cu, "bevel_factor_start", f0, frac, ease)
            key(cu, "bevel_factor_end", f0, frac, ease)
            key(cu, "bevel_factor_start", f1, 0.0, ease)
            key(cu, "bevel_factor_end", f1, 1.0, ease)
