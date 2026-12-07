"""Filled regions on 2D axes: the area under a curve, Riemann rectangles, polygons.

    area = ax.area(lambda x: x**2, 0, 1)              # shaded region; Create rises it out of the axis
    r2 = ax.riemann(lambda x: x**2, 0, 1, n=2)         # rectangles (right endpoints by default)
    self.play(Create(r2))                              # they grow up from the axis, one after another
    r4 = ax.riemann(lambda x: x**2, 0, 1, n=4)
    self.play(Refine(r2, r4))                          # each rectangle splits, the tops settle
    tri = ax.polygon([(-1, 1), (1, 1), (0, 0)])        # Create unfolds it from its first edge

Everything is a flat mesh in the axes' plane: a translucent fill plus an outline of constant
width. Moves are shape keys, so the outline stays crisp while the shape changes.
"""
import math

import bpy
from mathutils import Vector

from .keys import key
from .materials import alpha_socket, make
from .mob import Mob

FILL_Y, EDGE_Y = -0.004, -0.008      # depth in front of the grid and axes, behind curves (-0.01)


def _fill_material(name, color, theme, opacity):
    m = make(name, color, look=theme.look, glow=theme.plot_glow * 0.5, alpha=opacity)
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    return m


class _Builder:
    """Collects quads (XZ plane) for one mesh object; remembers which vertices belong to what."""

    def __init__(self, y):
        self.y, self.verts, self.faces = y, [], []

    def v(self, x, z):
        self.verts.append((x, self.y, z))
        return len(self.verts) - 1

    def quad(self, a, b, c, d):
        self.faces.append([a, b, c, d])

    def tri(self, a, b, c):
        self.faces.append([a, b, c])

    def segment(self, p, q, w):
        """A bar of width w from p to q (2D points), extended by w/2 at both ends so corners close.
        Returns the vertex indices at the p end and at the q end."""
        p, q = Vector(p), Vector(q)
        d = q - p
        if d.length < 1e-9:
            d = Vector((1, 0))
        d.normalize()
        n = Vector((-d.y, d.x)) * (w / 2)
        p, q = p - d * (w / 2), q + d * (w / 2)
        a, b = self.v(*(p + n)), self.v(*(p - n))
        c, e = self.v(*(q - n)), self.v(*(q + n))
        self.quad(a, b, c, e)
        return (a, b), (c, e)

    def object(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.verts, [], self.faces)
        me.update()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def _shape_key(ob, name, moves):
    """Relative shape key: moves = {vertex index: (dx, dz)}. Value 1 = moved, 0 = rest."""
    if ob.data.shape_keys is None:
        ob.shape_key_add(name="Basis", from_mix=False)
    sk = ob.shape_key_add(name=name, from_mix=False)
    for i, (dx, dz) in moves.items():
        co = sk.data[i].co
        sk.data[i].co = (co.x + dx, co.y, co.z + dz)
    sk.value = 0.0
    return sk


class _Region(Mob):
    """Fill (translucent) + optional outline; fades keep the fill at its opacity."""

    def _setup(self, theme, color, opacity, name):
        self.theme, self.color, self.opacity_fill = theme, color, opacity
        self.fill_mat = _fill_material(name, color, theme, opacity)
        self.edge_mat = make(name + "Edge", color, look=theme.look, glow=theme.plot_glow)

    def _fade(self, frame, value, mats=None, ease="smooth"):
        if mats is not None:
            return super()._fade(frame, value, mats, ease)
        key(alpha_socket(self.fill_mat), "default_value", frame, value * self.opacity_fill, ease)
        key(alpha_socket(self.edge_mat), "default_value", frame, value, ease)
        self._alpha = value

    def alpha_now(self):
        return 1.0 if self._alpha is None else self._alpha


class Area(_Region):
    """The region between y = f(x) and the x axis for a <= x <= b (clipped to the y range)."""

    def __init__(self, axes, fn, a, b, color=None, opacity=0.35, samples=120, name="Area"):
        super().__init__(name)
        self.root.parent = axes.root
        th = axes.theme
        self._setup(th, color or axes.next_color(), opacity, name)
        y0, y1 = axes.ranges[1][:2]
        base = axes.cross[1]
        fb = _Builder(FILL_Y)
        self.tops = []
        prev = None
        for k in range(samples + 1):
            x = a + (b - a) * k / samples
            try:
                y = float(fn(x))
            except (ValueError, ZeroDivisionError, OverflowError):
                y = base
            y = min(max(y, y0), y1)
            bx, bz = axes.c2l(x, base)[0], axes.c2l(x, base)[2]
            tx, tz = axes.c2l(x, y)[0], axes.c2l(x, y)[2]
            lo, hi = fb.v(bx, bz), fb.v(tx, tz)
            self.tops.append((hi, bz - tz))
            if prev:
                fb.quad(prev[0], lo, hi, prev[1])
            prev = (lo, hi)
        self.fill = self._add(fb.object(name), self.fill_mat)

    def create(self, f0, f1, ease):
        """Rises out of the axis while fading in."""
        sk = _shape_key(self.fill, "flat", {i: (0, dz) for i, dz in self.tops})
        self._visible(f0, True)
        key(sk, "value", f0, 1.0, ease)
        key(sk, "value", f1, 0.0, ease)
        self._fade(f0, 0.0)
        self._fade(f1, 1.0, ease=ease)


class Riemann(_Region):
    """n rectangles under y = f(x) on [a, b]. side: "right", "left" or "mid" (where each
    rectangle meets the curve). stroke: outline width (world units)."""

    def __init__(self, axes, fn, a, b, n, side="right", color=None, opacity=0.35, stroke=None, name="Riemann"):
        super().__init__(name)
        self.root.parent = axes.root
        th = axes.theme
        self.axes, self.fn, self.a, self.b, self.n, self.side = axes, fn, a, b, n, side
        self._setup(th, color or axes.theme.named.get("orange", axes.next_color()), opacity, name)
        w = stroke if stroke is not None else th.stroke * (1.2 if n <= 20 else 0.7 if n <= 60 else 0.4)
        base = axes.cross[1]
        y0, y1 = axes.ranges[1][:2]
        t = {"left": 0.0, "mid": 0.5, "right": 1.0}[side]
        fb, eb = _Builder(FILL_Y), _Builder(EDGE_Y)
        self.rects = []          # (x0, x1, height, [fill top verts], [edge top verts], sides)
        bz = axes.c2l(0, base)[2]
        for i in range(n):
            x0, x1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            h = min(max(float(fn(x0 + (x1 - x0) * t)), y0), y1)
            p0, p1 = axes.c2l(x0, base), axes.c2l(x1, h)
            X0, X1, Z = p0[0], p1[0], p1[2]
            a0, a1 = fb.v(X0, bz), fb.v(X1, bz)
            t1, t0 = fb.v(X1, Z), fb.v(X0, Z)
            fb.quad(a0, a1, t1, t0)
            top = []
            # which vertices make up each side: Refine opens gaps (moves sides in) and draws the
            # new dividing lines down from the top (moves a vertical's bottom up)
            sides = {"fill_l": [a0, t0], "fill_r": [a1, t1], "edge_l": [], "edge_r": [],
                     "foot_l": [], "foot_r": [], "X": (X0, X1), "Z": Z}
            if w > 0:
                lo, up = eb.segment((X0, bz), (X0, Z), w)
                top += list(up)
                sides["edge_l"] += list(lo) + list(up)
                sides["foot_l"] += list(lo)
                lo, up = eb.segment((X1, bz), (X1, Z), w)
                top += list(up)
                sides["edge_r"] += list(lo) + list(up)
                sides["foot_r"] += list(lo)
                s0, s1 = eb.segment((X0, Z), (X1, Z), w)
                top += list(s0) + list(s1)
                sides["edge_l"] += list(s0)
                sides["edge_r"] += list(s1)
            self.rects.append((x0, x1, h, [t0, t1], top, sides))
        self.fill = self._add(fb.object(name), self.fill_mat)
        self.edge = self._add(eb.object(name + "Edge"), self.edge_mat) if w > 0 else None
        self.base_z = bz
        self.total = sum((r[1] - r[0]) * r[2] for r in self.rects)

    def _height_key(self, name, target):
        """Shape key on fill and outline: rectangle i's top moved to height target(i) (axis units)."""
        keys = []
        for ob, slot in ((self.fill, 3), (self.edge, 4)):
            if ob is None:
                continue
            moves = {}
            for i, r in enumerate(self.rects):
                dz = (self.axes.c2l(0, target(i))[2] - self.axes.c2l(0, r[2])[2])
                for v in r[slot]:
                    moves[v] = (0, dz)
            keys.append(_shape_key(ob, name, moves))
        return keys

    def height_at(self, x):
        """Height of the rectangle over x."""
        i = min(self.n - 1, max(0, int((x - self.a) / (self.b - self.a) * self.n)))
        return self.rects[i][2]

    def create(self, f0, f1, ease):
        """Rectangles grow up from the axis, left to right, overlapping."""
        base = self.axes.cross[1]
        self._visible(f0, True)
        self._fade(f0, 1.0)
        n = len(self.rects)
        span = f1 - f0
        if n > 30:                     # many thin ones: all together, as one sweep
            for sk in self._height_key("grow", lambda i: base):
                key(sk, "value", f0, 1.0, ease)
                key(sk, "value", f1, 0.0, ease)
            return
        each = span / (1 + 0.35 * (n - 1))
        for i in range(n):
            s = f0 + round(i * 0.35 * each)
            e = max(s + 1, round(s + each))
            for sk in self._grow_one(i, base):
                key(sk, "value", f0, 1.0, "step")
                key(sk, "value", s, 1.0, ease)
                key(sk, "value", e, 0.0, ease)

    def _grow_one(self, j, base):
        keys = []
        for ob, slot in ((self.fill, 3), (self.edge, 4)):
            if ob is None:
                continue
            r = self.rects[j]
            dz = self.axes.c2l(0, base)[2] - self.axes.c2l(0, r[2])[2]
            keys.append(_shape_key(ob, f"grow{j}", {v: (0, dz) for v in r[slot]}))
        return keys


class Polygon(_Region):
    """A filled polygon (convex, or star-shaped around its first point) with an outline.
    points: 2D points in the parent's plane (local X, Z)."""

    def __init__(self, points, color, theme, opacity=0.35, stroke=None, parent=None, name="Polygon"):
        super().__init__(name)
        if parent is not None:
            self.root.parent = parent
        self._setup(theme, color, opacity, name)
        w = theme.stroke * 0.9 if stroke is None else stroke
        self.points = [Vector(p) for p in points]
        fb, eb = _Builder(FILL_Y), _Builder(EDGE_Y)
        self.fill_ids = [fb.v(*p) for p in self.points]
        for k in range(1, len(self.points) - 1):
            fb.tri(self.fill_ids[0], self.fill_ids[k], self.fill_ids[k + 1])
        self.edge_ids = []             # per point: outline vertices that follow it
        ends = [[] for _ in self.points]
        if w > 0:
            m = len(self.points)
            for k in range(m):
                a, b = eb.segment(self.points[k], self.points[(k + 1) % m], w)
                ends[k] += list(a)
                ends[(k + 1) % m] += list(b)
        self.edge_ids = ends
        self.fill = self._add(fb.object(name), self.fill_mat)
        self.edge = self._add(eb.object(name + "Edge"), self.edge_mat) if w > 0 else None

    def create(self, f0, f1, ease):
        """Unfolds from its first edge (points[0] -> points[1]) while fading in."""
        p, q = self.points[0], self.points[1]
        d = (q - p).normalized() if (q - p).length > 1e-9 else Vector((1, 0))

        def onto(v):
            return p + d * (v - p).dot(d)

        keys = [_shape_key(self.fill, "flat", {self.fill_ids[k]: tuple(onto(v) - v)
                                               for k, v in enumerate(self.points)})]
        if self.edge is not None:
            moves = {}
            for k, v in enumerate(self.points):
                for idx in self.edge_ids[k]:
                    moves[idx] = tuple(onto(v) - v)
            keys.append(_shape_key(self.edge, "flat", moves))
        self._visible(f0, True)
        for sk in keys:
            key(sk, "value", f0, 1.0, ease)
            key(sk, "value", f1, 0.0, ease)
        self._fade(f0, 0.0)
        self._fade(f0 + max(1, (f1 - f0) // 3), 1.0, ease=ease)


def refine(scene, a, b, f0, f1, ease):
    """Split rectangles a into b. b appears exactly where a was (each new rectangle at the height
    of the old one over its middle), then, overlapping:
      the new dividing lines draw down from the top        0%  - 25%
      the pieces pull a little apart                      10% - 35%
      each piece scales to its own height                 30% - 80%
      the gaps close again                                70% - 100%
    a disappears as b appears."""
    span = f1 - f0

    def at(t):
        return f0 + round(span * t)

    keys_h = b._height_key("from", lambda i: a.height_at((b.rects[i][0] + b.rects[i][1]) / 2))
    old_edges = {round(a.a + (a.b - a.a) * k / a.n, 9) for k in range(a.n + 1)}

    gap_moves = {"fill": {}, "edge": {}}
    draw_moves = {}
    for r in b.rects:
        sd = r[5]
        X0, X1 = sd["X"]
        g = min((X1 - X0) * 0.16, 0.12)
        for v in sd["fill_l"]:
            gap_moves["fill"][v] = (g / 2, 0)
        for v in sd["fill_r"]:
            gap_moves["fill"][v] = (-g / 2, 0)
        for v in sd["edge_l"]:
            gap_moves["edge"][v] = (g / 2, 0)
        for v in sd["edge_r"]:
            gap_moves["edge"][v] = (-g / 2, 0)
        # dividing lines that are new (not an old rectangle's side) start collapsed at the top
        old_top = b.axes.c2l(0, a.height_at((r[0] + r[1]) / 2))[2]
        for x, foot in ((r[0], sd["foot_l"]), (r[1], sd["foot_r"])):
            if round(x, 9) not in old_edges:
                for v in foot:
                    draw_moves[v] = (0, old_top - b.base_z)

    b._visible(f0, True)
    b._fade(f0, 1.0)
    for sk in keys_h:
        key(sk, "value", f0, 1.0, "step")
        key(sk, "value", at(0.30), 1.0, ease)
        key(sk, "value", at(0.80), 0.0, ease)
    gk = [_shape_key(b.fill, "gap", gap_moves["fill"])]
    if b.edge is not None:
        gk.append(_shape_key(b.edge, "gap", gap_moves["edge"]))
        if draw_moves:
            dk = _shape_key(b.edge, "draw", draw_moves)
            key(dk, "value", f0, 1.0, ease)
            key(dk, "value", at(0.25), 0.0, ease)
    for sk in gk:
        key(sk, "value", f0, 0.0, ease)
        key(sk, "value", at(0.35), 1.0, ease)
        key(sk, "value", at(0.70), 1.0, ease)
        key(sk, "value", f1, 0.0, ease)
    a._visible(f0 + 1, False)
