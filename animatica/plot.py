"""Curves on axes: graphs y = f(x) and parametric curves, drawn as glowing tubes.

    g = ax.plot(lambda x: x**2 / 4)                     # y = f(x) over the x range
    h = ax.plot_parametric(lambda t: (cos(t), sin(t), t / 4), t_range=(0, 12))   # 3D helix
    self.play(Create(g))                                # traces itself in, left to right

The curve stays inside the axis ranges and breaks where f jumps (tan x) or is undefined (log x < 0).

A graph that changes shape (a family of curves, a transformation):

    g = ax.plot(lambda x: x**3 - 3*x, morph=True)       # one piece; hidden outside the axes window
    self.play(MorphTo(g, lambda x: -x**3 + x), duration=2)

Each point keeps its x and moves straight to its new height, so for curves linear in their
parameters (y = ax³ + bx² + cx + d) every in-between frame is the exact in-between curve, in step
with a Count of the parameters over the same time. The new curve must be defined over the whole x
range (no jumps).
"""
import math

import bpy
from mathutils import Vector

from .keys import key
from .materials import blend_smoothly, make
from .mob import Mob


class Graph(Mob):
    def __init__(self, axes, points_list, color, stroke, theme, name="Graph"):
        """points_list: list of segments, each a list of local positions (relative to the axes)."""
        super().__init__(name)
        self.root.parent = axes.root
        if axes.dims == 2:
            self.root.location = (0, -0.01, 0)      # just in front of the grid and axes
        self.axes = axes
        self.color = color
        self.mat = make(name, color, look=theme.look, glow=theme.plot_glow)
        self.segments = []                     # (object, curve data, length)
        for pts in points_list:
            if len(pts) < 2:
                continue
            cu = bpy.data.curves.new(name, "CURVE")
            cu.dimensions = "3D"
            cu.bevel_depth = stroke
            cu.bevel_resolution = 3
            cu.use_fill_caps = True
            cu.bevel_factor_mapping_start = cu.bevel_factor_mapping_end = "SPLINE"   # even speed along it
            sp = cu.splines.new("POLY")
            sp.points.add(len(pts) - 1)
            for p, co in zip(sp.points, pts):
                p.co = (*co, 1.0)
            ob = bpy.data.objects.new(name, cu)
            bpy.context.scene.collection.objects.link(ob)
            self._add(ob, self.mat)
            length = sum((Vector(b) - Vector(a)).length for a, b in zip(pts, pts[1:]))
            self.segments.append((ob, cu, length))

    def create(self, f0, f1, ease):
        """Trace the curve from its start; separate pieces one after another, at one speed."""
        total = sum(L for _, _, L in self.segments) or 1.0
        done = 0.0
        span = f1 - f0
        for i, (ob, cu, L) in enumerate(self.segments):
            # the whole tracing is one eased motion; each piece takes its share of it
            s = f0 + round(span * done / total)
            e = f0 + round(span * (done + L) / total)
            e = max(e, s + 1)
            self._visible(s, True, [ob])
            key(cu, "bevel_factor_end", s, 0.0, ease if i == 0 else "linear")
            last = i == len(self.segments) - 1
            key(cu, "bevel_factor_end", e, 1.0, ease if last else "linear")
            done += L
        self._alpha = 1.0

    # ------------------------------------------------------------ morphing (plot(..., morph=True))
    def _make_morphable(self, xs, window):
        """One unclipped piece: trace by x (not by length, which runs far outside the window), and
        a material that hides whatever lies outside the axes window (lx0, lx1, lz0, lz1, local)."""
        self.xs = xs
        self.shape = None                     # the shape key currently shown (None = the basis)
        for _, cu, _ in self.segments:
            cu.bevel_factor_mapping_start = cu.bevel_factor_mapping_end = "RESOLUTION"
        _clip_to(self.mat, self.axes.root, window)

    def morph(self, fn, f0, f1, ease):
        """Move every point to (x, fn(x)) between frames f0 and f1 (shape keys, keyed per frame)."""
        from .scene import _progress
        if not hasattr(self, "xs"):
            raise ValueError("MorphTo needs a graph made with ax.plot(fn, morph=True)")
        ob = self.segments[0][0]
        if ob.data.shape_keys is None:
            ob.shape_key_add(name="Basis", from_mix=False)
        new = ob.shape_key_add(name=f"Morph{len(ob.data.shape_keys.key_blocks)}", from_mix=False)
        for p, x in zip(new.data, self.xs):
            y = _safe(fn, x)
            if y is None:
                raise ValueError(f"MorphTo: the new curve is undefined at x = {x:g}")
            p.co = self.axes.c2l(x, y)
        old = self.shape
        for f in range(f0, f1 + 1):
            t = _progress(f0, f1, ease, f)
            key(new, "value", f, t, "linear")
            if old is not None:
                key(old, "value", f, 1.0 - t, "linear")
        self.shape = new


def _clip_to(mat, axes_root, window):
    """Make the material see-through outside a rectangle of the axes' own space (x and z)."""
    lx0, lx1, lz0, lz1 = window
    nt = mat.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.object = axes_root
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    inside = None
    for axis, lo, hi in (("X", lx0, lx1), ("Z", lz0, lz1)):
        for op, edge in (("GREATER_THAN", lo), ("LESS_THAN", hi)):
            m = nt.nodes.new("ShaderNodeMath")
            m.operation = op
            nt.links.new(sep.outputs[axis], m.inputs[0])
            m.inputs[1].default_value = edge
            if inside is None:
                inside = m
            else:
                both = nt.nodes.new("ShaderNodeMath")
                both.operation = "MULTIPLY"
                nt.links.new(inside.outputs[0], both.inputs[0])
                nt.links.new(m.outputs[0], both.inputs[1])
                inside = both
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(inside.outputs[0], mix.inputs["Fac"])
    nt.links.new(clear.outputs[0], mix.inputs[1])
    nt.links.new(bsdf.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    blend_smoothly(mat)


def _segments(points, inside, jump):
    """Split a sampled curve where it leaves the ranges, is undefined, or jumps."""
    segs, cur, prev = [], [], None
    for p in points:
        ok = p is not None and inside(p)
        if ok and prev is not None and jump(prev, p):
            ok_break = True
        else:
            ok_break = False
        if not ok or ok_break:
            if len(cur) > 1:
                segs.append(cur)
            cur = []
        if ok:
            cur.append(p)
        prev = p if ok else None
    if len(cur) > 1:
        segs.append(cur)
    return segs


def _to_edge(seg, fn, step, y0, y1):
    """Extend a clipped piece of y = f(x) exactly to the range edge it leaves through (bisection),
    so curves like tan x reach the top and bottom instead of stopping a sample short."""
    def extend(x_in, x_out):
        y_out = _safe(fn, x_out)
        if y_out is None or y0 <= y_out <= y1:
            return None
        edge = y1 if y_out > y1 else y0
        a, b = x_in, x_out
        for _ in range(40):
            m = (a + b) / 2
            ym = _safe(fn, m)
            if ym is not None and y0 <= ym <= y1:
                a = m
            else:
                b = m
        y_a = _safe(fn, a)
        if y_a is None or abs(y_a - edge) > (y1 - y0) * 0.02:
            return None
        return (a, edge)

    head = extend(seg[0][0], seg[0][0] - step)
    tail = extend(seg[-1][0], seg[-1][0] + step)
    return ([head] if head else []) + seg + ([tail] if tail else [])


def _safe(fn, *a):
    try:
        v = fn(*a)
    except (ValueError, ZeroDivisionError, OverflowError):
        return None
    if isinstance(v, (int, float)):
        return float(v) if math.isfinite(v) else None
    v = tuple(float(c) for c in v)
    return v if all(math.isfinite(c) for c in v) else None


def plot(axes, fn, x_range=None, color=None, stroke=None, samples=400, morph=False):
    """y = fn(x) on these axes (in the x-z plane for ThreeDAxes). morph=True (2D axes): one piece
    that MorphTo can reshape, cut off at the axes window by its material instead of clipped."""
    x0, x1 = (x_range or axes.ranges[0][:2])[:2]
    (y0, y1) = axes.ranges[1][:2] if axes.dims == 2 else axes.ranges[2][:2]
    if morph:
        if axes.dims != 2:
            raise ValueError("morph=True needs 2D Axes")
        xs = [x0 + (x1 - x0) * k / samples for k in range(samples + 1)]
        pts = []
        for x in xs:
            y = _safe(fn, x)
            if y is None:
                raise ValueError(f"plot(morph=True): the curve is undefined at x = {x:g}")
            pts.append(axes.c2l(x, y))
        g = _make(axes, [pts], color, stroke)
        (ax0, ax1), (ay0, ay1) = axes.ranges[0][:2], (y0, y1)
        lo, hi = axes.c2l(ax0, ay0), axes.c2l(ax1, ay1)
        g._make_morphable(xs, (lo[0], hi[0], lo[2], hi[2]))
        return g
    pad = (y1 - y0) * 1e-3
    pts = []
    for k in range(samples + 1):
        x = x0 + (x1 - x0) * k / samples
        y = _safe(fn, x)
        pts.append(None if y is None else (x, y))

    def inside(p):
        return y0 - pad <= p[1] <= y1 + pad

    def jump(a, b):
        return abs(b[1] - a[1]) > (y1 - y0) * 0.5

    segs = _segments(pts, inside, jump)
    step = (x1 - x0) / samples
    segs = [_to_edge(seg, fn, step, y0, y1) for seg in segs]
    to_local = (lambda p: axes.c2l(p[0], p[1])) if axes.dims == 2 else (lambda p: axes.c2l(p[0], 0, p[1]))
    return _make(axes, [[to_local(p) for p in s] for s in segs], color, stroke)


def plot_parametric(axes, fn, t_range=(0, 1), color=None, stroke=None, samples=400):
    """fn(t) -> (x, y) or (x, y, z) in axis coordinates."""
    t0, t1 = t_range
    pts = []
    for k in range(samples + 1):
        v = _safe(fn, t0 + (t1 - t0) * k / samples)
        pts.append(v)
    rng = axes.ranges

    def inside(p):
        return all(r[0] - 1e-6 <= c <= r[1] + 1e-6 for c, r in zip(p, rng))

    span = max(r[1] - r[0] for r in rng)

    def jump(a, b):
        return math.dist(a, b) > span * 0.5

    segs = _segments(pts, inside, jump)
    return _make(axes, [[axes.c2l(*p) for p in s] for s in segs], color, stroke)


def _make(axes, segs, color, stroke):
    th = axes.theme
    color = color or axes.next_color()        # palette[0] is the axes' white: curves use the accents
    g = Graph(axes, segs, color, stroke or th.stroke * th.plot_stroke, th)
    return g
