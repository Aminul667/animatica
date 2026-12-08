"""Lines, arrows, arcs, circles and angle marks. Each is a stroke that draws itself (Create).

    ab = Line(A, B)                         # A, B: points or Dots; a line's ends stay on moving Dots
    Arrow(p, q, bend=40, tips="both")       # bend: a curved arrow (degrees, + bulges to the left)
    Arc((0, 0, 0), 1.5, start=0, angle=120)
    Circle((0, 0, 0), 1.5)
    Angle(A, B, C, label=r"\\theta")        # the angle at B; a right angle gets a small square

Positions are world coordinates unless parent= is given (then local to it, as ax.vector does).
Shapes lie in the screen plane (XZ, facing -Y) unless normal= says otherwise.
"""
import math

import bpy
from mathutils import Vector

from .geometry import cone
from .keys import key
from .materials import make
from .mob import Mob
from .theme import DEFAULT

SCREEN = Vector((0, -1, 0))          # toward the default camera


def _point(p):
    """A position from a point or a Dot (its current world position)."""
    if hasattr(p, "root") and hasattr(p, "ball"):
        from .scene import _world
        return _world(p.root).to_translation()
    return Vector(p)


def _rotate(v, axis, a):
    """v rotated by angle a about the unit axis (Rodrigues)."""
    return v * math.cos(a) + axis.cross(v) * math.sin(a) + axis * axis.dot(v) * (1 - math.cos(a))


class Stroke(Mob):
    """A traced curve (one POLY spline) with optional cone tips. The base of the shapes here."""

    def __init__(self, name, color, stroke, theme, parent=None):
        super().__init__(name)
        if parent is not None:
            self.root.parent = parent
        self.theme = theme
        self.color = color
        self.stroke = stroke
        self.mat = make(name, color, look=theme.look, glow=theme.plot_glow)
        self.curve = None
        self.tip_start = self.tip_end = None
        self.label = None

    def _build(self, pts):
        cu = bpy.data.curves.new(self.name, "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = self.stroke
        cu.bevel_resolution = 3
        cu.use_fill_caps = True
        cu.bevel_factor_mapping_start = cu.bevel_factor_mapping_end = "SPLINE"
        sp = cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for p, co in zip(sp.points, pts):
            p.co = (*co, 1.0)
        self.obj = bpy.data.objects.new(self.name, cu)
        bpy.context.scene.collection.objects.link(self.obj)
        self._add(self.obj, self.mat)
        self.curve = cu
        self.points = [Vector(p) for p in pts]

    def _tip(self, at, direction, length):
        return self._add(cone(self.name + "Tip", at, direction, self.stroke * 3.2, length), self.mat)

    def create(self, f0, f1, ease):
        """Draws from its start; tips arrive as the stroke reaches them; a label fades in last."""
        grow = f0 + max(2, round((f1 - f0) * (0.8 if self.label else 1.0)))
        self._visible(f0, True, [self.obj])
        key(self.curve, "bevel_factor_end", f0, 0.0, ease)
        key(self.curve, "bevel_factor_end", grow, 1.0, ease)
        for tip, on in ((self.tip_start, f0), (self.tip_end, max(f0 + 1, grow - 3))):
            if tip is not None:
                done = on + 3 if tip is self.tip_start else grow
                self._visible(on, True, [tip])
                key(tip, "scale", on, (0.001,) * 3, "linear")
                key(tip, "scale", done, (1, 1, 1), ease)
        if self.label is not None:
            self.label._visible(grow, True)
            self.label._fade(grow, 0.0)
            self.label._fade(max(grow + 1, f1), 1.0, ease=ease)
        self._alpha = 1.0


class Line(Stroke):
    """A line from a to b that draws itself from a.
    a, b: points or Dots. With Dots, the ends stay on them when they move (a straight line
    without tips; arrows and bent lines keep the shape they were built with).
    tips: None, 'end', 'start' or 'both'. bend: degrees of arc, + bulges to the left of a -> b.
    label: LaTeX beside the middle (direction 'u', 'd', 'l', 'r', 'ur'...)."""

    def __init__(self, a, b, color=None, stroke=None, tips=None, bend=0.0, label=None, direction="u",
                 label_size=None, normal=None, theme=DEFAULT, parent=None, name="Line"):
        stroke = stroke or theme.stroke * theme.plot_stroke
        super().__init__(name, color or theme.text, stroke, theme, parent)
        self.ends = (a, b)
        pa, pb = _point(a), _point(b)
        n = Vector(normal).normalized() if normal is not None else SCREEN
        chord = pb - pa
        L = chord.length
        arc = L if abs(bend) < 1e-6 else L * math.radians(abs(bend)) / (2 * math.sin(math.radians(abs(bend)) / 2))
        tl = min(stroke * 14, arc * 0.35)              # tip length (short arrows get short tips)
        back = tl * 0.85                               # the shaft stops where a tip's cone begins
        if abs(bend) < 1e-6:
            d = chord.normalized()
            s = pa + d * back if tips in ("start", "both") else pa
            e = pb - d * back if tips in ("end", "both") else pb
            pts = [s, e]
            ta, tb = -d, d
        else:
            th = math.radians(bend)
            R = L / (2 * math.sin(abs(th) / 2))
            mid = (pa + pb) / 2
            left = n.cross(chord).normalized()          # to the left of a -> b, seen from the viewer
            centre = mid - left * math.copysign(R * math.cos(th / 2), th)
            # rotate a about the centre (axis n flips with the bend's sign so a ends on b)
            axis = -n if th > 0 else n
            cut0 = back / R if tips in ("start", "both") else 0.0
            cut1 = back / R if tips in ("end", "both") else 0.0
            span = abs(th)
            ra = pa - centre
            k = max(8, int(math.degrees(span) / 3))
            pts = [centre + _rotate(ra, axis, cut0 + (span - cut0 - cut1) * i / k) for i in range(k + 1)]
            ta = -axis.cross(ra).normalized()
            tb = axis.cross(_rotate(ra, axis, span)).normalized()
        self._build(pts)
        if tips in ("start", "both"):
            self.tip_start = self._tip(pa, ta, tl)
        if tips in ("end", "both"):
            self.tip_end = self._tip(pb, tb, tl)
        if label:
            from .shapes import _label
            m = (pts[0] + pts[-1]) / 2 if abs(bend) < 1e-6 else pts[len(pts) // 2]
            self.label = _label(self, label, m, 0.1, direction, self.color, theme,
                                label_size or theme.label_size * 0.8)
        if not tips and abs(bend) < 1e-6:
            self._follow(a, b)

    def _follow(self, a, b):
        """Hook each end to its Dot, so the line stays attached when the Dot moves."""
        from .scene import _world
        ow = _world(self.obj)
        for i, p in enumerate((a, b)):
            if hasattr(p, "root") and hasattr(p, "ball"):
                h = self.obj.modifiers.new(f"Hook{i}", "HOOK")
                h.object = p.root
                h.vertex_indices_set([i])
                h.matrix_inverse = _world(p.root).inverted() @ ow


class Arrow(Line):
    """An arrow from start to end: the shaft draws itself and the tip arrives with it.
    tips='both' for a double arrow; bend=40 for a curved one."""

    def __init__(self, start, end, color=None, stroke=None, tips="end", bend=0.0, label=None,
                 direction="ur", label_size=None, theme=DEFAULT, parent=None, camera=None, flat=True,
                 normal=None):
        super().__init__(start, end, color=color or theme.color(1), stroke=stroke, tips=tips, bend=bend,
                         normal=normal, theme=theme, parent=parent, name="Arrow")
        if label:                                     # labels sit at the tip, as before
            from .shapes import _label
            size = label_size or theme.label_size * 0.8
            self.label = _label(self, label, _point(end), 0.1, direction, self.color, theme, size,
                                camera, flat)


class Arc(Stroke):
    """Part of a circle around centre, drawn counterclockwise (as seen by the viewer) from angle
    start (degrees, 0 = right) through angle degrees. tips: as for Line (an arc-shaped arrow)."""

    def __init__(self, centre=(0, 0, 0), radius=1.0, start=0.0, angle=90.0, color=None, stroke=None,
                 tips=None, normal=None, theme=DEFAULT, parent=None, name="Arc"):
        stroke = stroke or theme.stroke * theme.plot_stroke
        super().__init__(name, color or theme.text, stroke, theme, parent)
        c = _point(centre)
        n = Vector(normal).normalized() if normal is not None else SCREEN
        right = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
        right = (right - n * right.dot(n)).normalized()
        up = Vector((0, 0, 1)) if normal is None else n.cross(right)     # screen plane: up is +Z
        tl = min(stroke * 14, radius * math.radians(abs(angle)) * 0.35)
        back = tl * 0.85 / radius
        a0 = math.radians(start) + (back if tips in ("start", "both") else 0.0)
        a1 = math.radians(start + angle) - (back if tips in ("end", "both") else 0.0)
        k = max(8, int(abs(angle) / 3))

        def at(a):
            return c + (right * math.cos(a) + up * math.sin(a)) * radius

        def tangent(a):
            return (-right * math.sin(a) + up * math.cos(a)) * math.copysign(1, angle)

        self._build([at(a0 + (a1 - a0) * i / k) for i in range(k + 1)])
        s0, s1 = math.radians(start), math.radians(start + angle)
        if tips in ("start", "both"):
            self.tip_start = self._tip(at(s0), -tangent(s0), tl)
        if tips in ("end", "both"):
            self.tip_end = self._tip(at(s1), tangent(s1), tl)


class Circle(Arc):
    """A whole circle, drawn from start (degrees) all the way round."""

    def __init__(self, centre=(0, 0, 0), radius=1.0, start=90.0, color=None, stroke=None, normal=None,
                 theme=DEFAULT, parent=None):
        super().__init__(centre, radius, start=start, angle=360.0, color=color, stroke=stroke,
                         normal=normal, theme=theme, parent=parent, name="Circle")


class Angle(Stroke):
    """The angle a-b-c marked at the vertex b: an arc from ba to bc (the smaller way round), or a
    small square for a right angle. a, b, c: points or Dots. label: LaTeX beside it, e.g. r"\\theta".
    radius: arc size; colour: the theme highlight unless given."""

    def __init__(self, a, b, c, radius=0.45, label=None, label_size=None, color=None, stroke=None,
                 right_angle=True, theme=DEFAULT, parent=None):
        stroke = stroke or theme.stroke * 1.2
        super().__init__("Angle", color or theme.highlight_color, stroke, theme, parent)
        pa, pb, pc = _point(a), _point(b), _point(c)
        u, w = (pa - pb).normalized(), (pc - pb).normalized()
        ang = u.angle(w)
        self.degrees = math.degrees(ang)
        bis = (u + w).normalized()
        if right_angle and abs(self.degrees - 90) < 0.5:
            s = radius * 0.7
            pts = [pb + u * s, pb + (u + w) * s, pb + w * s]
            reach = s * 1.414
        else:
            axis = u.cross(w).normalized()
            k = max(6, int(self.degrees / 3))
            pts = [pb + _rotate(u, axis, ang * i / k) * radius for i in range(k + 1)]
            reach = radius
        self._build(pts)
        if label:
            from .tex import Tex
            size = label_size or theme.label_size * 0.8
            t = Tex(label, height=size, color=self.color, theme=theme)
            # beside the mark, along the bisector, clear of it by the label's own size
            t.root.location = pb + bis * (reach + 0.12 + max(t.width, t.height) / 2)
            self.adopt(t)
            self.label = t
