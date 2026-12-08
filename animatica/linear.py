"""Linear maps: a plane of grid lines, and ApplyMatrix to move it (and vectors, dots, graphs) by a
matrix.

    ax = Axes(x_range=(-5, 5, 1), y_range=(-3, 3, 1), grid=True)    # the fixed background
    plane = ax.plane()                                              # the grid that moves
    i, j = ax.vector(1, 0), ax.vector(0, 1)
    self.play(Create(plane), Create(i), Create(j))
    self.play(ApplyMatrix([[1, 1], [0, 1]], plane, i, j), duration=2)   # a shear
    self.play(ApplyMatrix([[0, -1], [1, 0]], plane, i, j), duration=2)  # then a quarter turn

Matrices act on the axes' coordinates and stack (the second one applies after the first).
In between, every point moves straight from where the old matrix puts it to where the new one does:
(1 - t) A + t B. Grid lines, graphs and vector shafts morph with shape keys (lines keep their
thickness); arrow tips and labels are keyed frame by frame to stay on the tips.
"""
import bpy
from mathutils import Matrix, Vector

from .animations import Animation
from .keys import key, value_at
from .materials import make
from .mob import Mob
from .theme import DEFAULT


# ------------------------------------------------------------------ coordinates
def _space(mob):
    """(dims, units) of the coordinates the mob lives in (its axes, or plain screen units)."""
    ax = getattr(mob, "axes", None)
    if ax is None:
        return 2, (1.0, 1.0)
    return (3 if ax.dims == 3 else 2), tuple(ax.units)


def _map(p, A, space):
    """Local position p moved by matrix A (acting on coordinates); depth is kept in 2D."""
    dims, u = space
    p = Vector(p)
    if dims == 2:
        c = A @ Vector((p.x / u[0], p.z / u[1]))
        return Vector((c[0] * u[0], p.y, c[1] * u[1]))
    c = A @ Vector((p.x / u[0], p.y / u[1], p.z / u[2]))
    return Vector((c[0] * u[0], c[1] * u[1], c[2] * u[2]))


def _lerp(A, B, t):
    return Matrix([[a * (1 - t) + b * t for a, b in zip(ra, rb)] for ra, rb in zip(A, B)])


def _now(mob, dims):
    A = getattr(mob, "_matrix", None)
    return A.copy() if A is not None else Matrix.Identity(dims)


# ------------------------------------------------------------------ shape keys
def _basis_points(ob):
    keys = ob.data.shape_keys
    if keys is not None:
        return [Vector(d.co) for d in keys.key_blocks[0].data]
    return [Vector(p.co[:3]) for sp in ob.data.splines for p in sp.points]


def _morph(ob, targets, f0, f1, ease):
    """Blend a curve from its current shape to targets (one per point) with a new shape key."""
    if ob.data.shape_keys is None:
        ob.shape_key_add(name="Basis", from_mix=False)
    prev = ob.get("matrix_key")
    kb = ob.shape_key_add(name=f"M{len(ob.data.shape_keys.key_blocks)}", from_mix=False)
    for d, t in zip(kb.data, targets):
        d.co = t
    key(kb, "value", f0, 0.0, ease)
    key(kb, "value", f1, 1.0, ease)
    if prev:
        old = ob.data.shape_keys.key_blocks[prev]
        key(old, "value", f0, 1.0, ease)
        key(old, "value", f1, 0.0, ease)
    ob["matrix_key"] = kb.name


def _morph_curves(objs, B, space, f0, f1, ease):
    for ob in objs:
        _morph(ob, [_map(p, B, space) for p in _basis_points(ob)], f0, f1, ease)


# ------------------------------------------------------------------ the plane
def _hex(c):
    h = c.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _gradient(stops, t):
    """Colour at t (0..1) along the stops (sRGB tuples), blended evenly between neighbours."""
    t = min(max(t, 0.0), 1.0) * (len(stops) - 1)
    i = min(int(t), len(stops) - 2)
    a, b, k = stops[i], stops[i + 1], t - i
    return tuple(x + (y - x) * k for x, y in zip(a, b))


class Plane(Mob):
    """Grid lines that a matrix can move (see ApplyMatrix); usually made with ax.plane().
    Every line keeps the colour of where it started, along a gradient (by default red on the
    left/bottom, through gold, to blue on the right/top), so you can follow each line to where it
    lands; the lines through the origin are white. Thin and dim, so vectors read on top.
    step: line spacing (coordinates); extent: how far past the axes the lines reach (x the axes'
    size), so the plane still fills the view after it is squeezed or turned.
    colors: the gradient stops (names or hex); dim: brightness of the lines."""

    def __init__(self, axes, step=1.0, extent=1.0, colors=("red", "gold", "blue"), axis_color=None,
                 stroke=None, dim=0.75, theme=DEFAULT):
        super().__init__("Plane")
        self.axes = axes
        self.root.parent = axes.root
        (ax0, ax1, _), (ay0, ay1, _) = axes.ranges[:2]
        px, py = extent * (ax1 - ax0), extent * (ay1 - ay0)
        x0, x1, y0, y1 = ax0 - px, ax1 + px, ay0 - py, ay1 + py
        ux, uy = axes.units[:2]
        depth = -0.005                                  # in front of the fixed grid, behind vectors
        stops = [_hex(theme.named.get(c, c) if c != "highlight" else theme.highlight_color) for c in colors]

        def ticks(lo, hi):
            k, out = int(lo // step), []
            while k * step <= hi + 1e-9:
                if k * step >= lo - 1e-9:
                    out.append(k * step)
                k += 1
            return out

        stroke = stroke or theme.stroke * 0.55
        self.curves = []
        for x in ticks(x0, x1):                 # vertical lines, coloured by x within the axes
            seg = [(x * ux, depth, y0 * uy), (x * ux, depth, y1 * uy)]
            if abs(x) < 1e-9:
                self.curves.append(self._curve("PlaneAxis", [seg], axis_color or theme.text, stroke * 1.5, theme, 1.3))
            else:
                c = _gradient(stops, (x - ax0) / (ax1 - ax0))
                self.curves.append(self._curve("PlaneLine", [seg], c, stroke, theme, dim))
        for y in ticks(y0, y1):                 # horizontal lines, coloured by y
            seg = [(x0 * ux, depth, y * uy), (x1 * ux, depth, y * uy)]
            if abs(y) < 1e-9:
                self.curves.append(self._curve("PlaneAxis", [seg], axis_color or theme.text, stroke * 1.5, theme, 1.3))
            else:
                c = _gradient(stops, (y - ay0) / (ay1 - ay0))
                self.curves.append(self._curve("PlaneLine", [seg], c, stroke, theme, dim))

    def _curve(self, name, segs, color, stroke, theme, glow):
        cu = bpy.data.curves.new(name, "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = stroke
        cu.bevel_resolution = 2
        cu.bevel_factor_mapping_start = cu.bevel_factor_mapping_end = "SPLINE"
        for a, b in segs:
            sp = cu.splines.new("POLY")
            sp.points.add(1)
            sp.points[0].co, sp.points[1].co = (*a, 1.0), (*b, 1.0)
        ob = bpy.data.objects.new(name, cu)
        bpy.context.scene.collection.objects.link(ob)
        self._add(ob, make(name, color, look=theme.look, glow=glow))
        return ob

    def create(self, f0, f1, ease):
        """Every line draws itself at once, from the bottom and from the left."""
        self._visible(f0, True)
        for ob in self.curves:
            key(ob.data, "bevel_factor_end", f0, 0.0, ease)
            key(ob.data, "bevel_factor_end", f1, 1.0, ease)
        self._alpha = 1.0

    def _apply(self, A, B, f0, f1, ease):
        _morph_curves(self.curves, B, _space(self), f0, f1, ease)


# ------------------------------------------------------------------ showing a matrix
def _num(v):
    return str(int(round(v))) if abs(v - round(v)) < 1e-9 else f"{v:g}"


class MatrixTex(Mob):
    r"""A matrix whose columns wear the colours of the vectors they describe (the first column is
    where the first basis vector lands), on a dark card so it reads over the plane.
        m = MatrixTex([[1, 1], [0, 1]], colors=("green", "purple")).move_to((4.5, 0, 2.5))
        self.play(FadeIn(m))
    colors: one per column (theme names or hex; None = text colour); card=False: no card."""

    def __init__(self, matrix, colors=None, height=0.55, card=True, theme=DEFAULT):
        super().__init__("Matrix")
        rows = [list(r) for r in matrix]
        names = []
        for j in range(len(rows[0])):
            c = colors[j] if colors and j < len(colors) else None
            names.append(c)
        cells = []
        for r in rows:
            cells.append(" & ".join(
                (r"\color{%s}{%s}" % (names[j], _num(v)) if names[j] in theme.named or names[j] == "highlight"
                 else (r"\textcolor[HTML]{%s}{%s}" % (names[j].lstrip("#").upper(), _num(v)) if names[j] else _num(v)))
                for j, v in enumerate(r)))
        latex = r"\begin{pmatrix} " + r" \\ ".join(cells) + r" \end{pmatrix}"
        from .tex import Tex
        self.tex = Tex(latex, height=height, theme=theme)
        self.tex.root.location = (0, -0.035, 0)            # in front of the plane's lines
        self.adopt(self.tex)
        self.card = None
        if card:
            pad = height * 0.45
            w, h = self.tex.width + 2 * pad, self.tex.height + 2 * pad
            bpy.ops.mesh.primitive_plane_add(size=1)
            card_ob = bpy.context.active_object
            card_ob.name = "MatrixCard"
            for v in card_ob.data.vertices:              # real size (a scaled plane rounds unevenly)
                v.co.x *= w
                v.co.y *= h
            card_ob.rotation_euler = (1.5707963, 0, 0)
            card_ob.location = (0, -0.03, 0)
            bev = card_ob.modifiers.new("Round", "BEVEL")
            bev.affect, bev.width, bev.segments = "VERTICES", min(w, h) * 0.18, 6
            self.card = self._add(card_ob, make("MatrixCard", theme.background, look="flat"))


# ------------------------------------------------------------------ moving each kind of mob
def _apply_vector(v, A, B, f0, f1, ease):
    """Shaft by shape key; tip and label keyed every frame so they stay on the moving tip."""
    from .scene import _progress
    space = _space(v)
    tip = v.tip_end
    tl = tip["length"] if tip is not None else 0.0
    full = tl / 0.35 if tl else 0.0                       # below this length the tip shrinks

    def ends(M):
        s, e = _map(v.start, M, space), _map(v.end, M, space)
        return s, e, (e - s)

    off = value_at(v.root, "location", f0)                # moved by HeadToTail: parts are local to it
    s1, e1, d1 = ends(B)
    back = tl * 0.85
    shaft_end = e1 - d1.normalized() * back if d1.length > 1e-6 else s1
    _morph(v.obj, [s1 - off, shaft_end - off], f0, f1, ease)
    label0 = value_at(v.label.root, "location", f0) if v.label is not None else None
    prev_q = None
    for f in range(f0, f1 + 1):
        M = _lerp(A, B, _progress(f0, f1, ease, f))
        s, e, d = ends(M)
        if tip is not None:
            sc = min(1.0, d.length / full) if full else 1.0
            dn = d.normalized() if d.length > 1e-6 else Vector((1, 0, 0))
            q = Vector((0, 0, 1)).rotation_difference(dn)
            if prev_q is not None:
                q.make_compatible(prev_q)
            prev_q = q
            key(tip, "location", f, e - dn * tl * sc - off, "linear")
            key(tip, "rotation_quaternion", f, q, "linear")
            key(tip, "scale", f, (sc, sc, sc), "linear")
        if label0 is not None:
            # keep the label on the same side of the vector: its offset from the tip turns with it
            d0 = v.end - v.start
            turn = d0.rotation_difference(d) if d.length > 1e-6 and d0.length > 1e-6 else None
            off_label = label0 - (v.end - off)
            if turn is not None:
                off_label = turn @ off_label
            key(v.label.root, "location", f, e - off + off_label, "linear")


def _apply_dot(d, A, B, f0, f1, ease):
    space = _space(d)
    home = d._home if hasattr(d, "_home") else value_at(d.root, "location", f0)
    d._home = home
    key(d.root, "location", f0, _map(home, A, space), ease)
    key(d.root, "location", f1, _map(home, B, space), ease)


class ApplyMatrix(Animation):
    """Move mobs by a matrix: 2x2 on 2D axes, 3x3 on ThreeDAxes. Works on ax.plane(), vectors
    (ax.vector), dots (ax.dot), graphs (ax.plot) and straight Lines.
        self.play(ApplyMatrix([[2, 1], [0, 1]], plane, v), duration=2)"""

    def __init__(self, matrix, *mobs, **kw):
        super().__init__(mobs[0] if mobs else None, **kw)
        self.matrix = Matrix(matrix)
        self.mobs = mobs

    def apply(self, scene, f0, f1):
        from .lines import Vector as Vec, Stroke
        from .plot import Graph
        from .shapes import Dot
        for m in self.mobs:
            dims, _ = _space(m)
            A = _now(m, dims)
            B = self.matrix.to_2x2() if dims == 2 and len(self.matrix) > 2 else self.matrix
            B = B @ A
            if isinstance(m, Plane):
                m._apply(A, B, f0, f1, self.ease)
            elif isinstance(m, Vec):
                _apply_vector(m, A, B, f0, f1, self.ease)
            elif isinstance(m, Dot):
                _apply_dot(m, A, B, f0, f1, self.ease)
            elif isinstance(m, Graph):
                _morph_curves([ob for ob, _, _ in m.segments], B, _space(m), f0, f1, self.ease)
            elif isinstance(m, Stroke):
                _morph_curves([m.obj], B, _space(m), f0, f1, self.ease)
            else:
                raise TypeError(f"ApplyMatrix can't move a {type(m).__name__} yet")
            m._matrix = B
