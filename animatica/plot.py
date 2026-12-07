"""Curves on axes: graphs y = f(x) and parametric curves, drawn as glowing tubes.

    g = ax.plot(lambda x: x**2 / 4)                     # y = f(x) over the x range
    h = ax.plot_parametric(lambda t: (cos(t), sin(t), t / 4), t_range=(0, 12))   # 3D helix
    self.play(Create(g))                                # traces itself in, left to right

The curve stays inside the axis ranges and breaks where f jumps (tan x) or is undefined (log x < 0).
"""
import math

import bpy
from mathutils import Vector

from .keys import key
from .materials import make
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


def plot(axes, fn, x_range=None, color=None, stroke=None, samples=400):
    """y = fn(x) on these axes (in the x-z plane for ThreeDAxes)."""
    x0, x1 = (x_range or axes.ranges[0][:2])[:2]
    (y0, y1) = axes.ranges[1][:2] if axes.dims == 2 else axes.ranges[2][:2]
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
    n = getattr(axes, "_plots", 0)
    axes._plots = n + 1
    color = color or th.color(1 + n)          # palette[0] is the axes' white: curves use the accents
    g = Graph(axes, segs, color, stroke or th.stroke * th.plot_stroke, th)
    return g
