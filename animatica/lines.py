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
from mathutils import Vector as V

from .geometry import cone
from .keys import key, hold
from .materials import make, alpha_socket
from .mob import Mob
from .theme import DEFAULT

SCREEN = V((0, -1, 0))          # toward the default camera


def _point(p):
    """A position from a point or a Dot (its current world position)."""
    if hasattr(p, "root") and hasattr(p, "ball"):
        from .scene import _world
        return _world(p.root).to_translation()
    return V(p)


def _rotate(v, axis, a):
    """v rotated by angle a about the unit axis (Rodrigues)."""
    return v * math.cos(a) + axis.cross(v) * math.sin(a) + axis * axis.dot(v) * (1 - math.cos(a))


class Stroke(Mob):
    """A traced curve (one POLY spline) with optional cone tips. The base of the shapes here."""

    def __init__(self, name, color, stroke, theme, parent=None, glow=None):
        super().__init__(name)
        if parent is not None:
            self.root.parent = parent
        self.theme = theme
        self.color = color
        self.stroke = stroke
        self.mat = make(name, color, look=theme.look, glow=theme.plot_glow if glow is None else glow)
        self.curve = None
        self.tip_start = self.tip_end = None
        self.label = None
        self.halos = []                  # [(curve, start tip, end tip, material, opacity)] (add_halo)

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
        self.points = [V(p) for p in pts]

    def _tip(self, at, direction, length):
        o = self._add(cone(self.name + "Tip", at, direction, self.stroke * 3.2, length), self.mat)
        o["length"] = length
        return o

    def add_halo(self, width=3.0, opacity=0.22, layers=5):
        """A soft glow made of wider, see-through copies of the stroke (and its tips), animated with
        it. layers copies grow out to width (times the stroke's thickness), each fainter, so the glow
        fades out softly instead of ending in a hard edge. opacity: the total at the centre.
        Returns the stroke."""
        from .graphics import flat_material
        self.halos = []
        for k in range(1, layers + 1):
            f = k / layers                                   # 1/layers ... 1
            w = 1 + (width - 1) * f
            op = opacity / layers * (1.25 - 0.5 * f)         # the outer layers are fainter
            mat = flat_material(f"{self.name}Halo{k}", self.color, op, self.theme)
            mat.use_backface_culling = True       # one surface per layer, not two
            ob = self.obj.copy()
            ob.animation_data_clear()                # a copy would share (and change) the original's keys
            ob.data = self.obj.data.copy()
            ob.data.bevel_depth = self.stroke * w
            bpy.context.scene.collection.objects.link(ob)
            self._add(ob, mat)
            tips = []
            grow_tip = 1 + 0.45 * f                  # fatter, and reaching a little past the point
            for tip in (self.tip_start, self.tip_end):
                if tip is None:
                    tips.append(None)
                    continue
                t = tip.copy()
                t.animation_data_clear()
                t.data = tip.data.copy()
                for v in t.data.vertices:
                    v.co.x *= grow_tip
                    v.co.y *= grow_tip
                    v.co.z *= 1 + 0.15 * f
                bpy.context.scene.collection.objects.link(t)
                tips.append(self._add(t, mat))
            self.halos.append((ob.data, tips[0], tips[1], mat, op))
        return self

    def _fade(self, frame, value, mats=None, ease="smooth"):
        super()._fade(frame, value, mats, ease)
        if mats is None:                                 # each halo layer keeps its own see-through-ness
            for _, _, _, m, op in getattr(self, "halos", []):
                key(alpha_socket(m), "default_value", frame, value * op, ease)

    def create(self, f0, f1, ease):
        """Draws from its start; tips arrive as the stroke reaches them; a label fades in last."""
        grow = f0 + max(2, round((f1 - f0) * (0.8 if self.label else 1.0)))
        halos = getattr(self, "halos", [])
        curves = [self.curve] + [h[0] for h in halos]
        starts = [self.tip_start] + [h[1] for h in halos]
        ends = [self.tip_end] + [h[2] for h in halos]
        self._visible(f0, True, [o for o in self.parts if o.type == "CURVE"])
        if self._alpha is not None and self._alpha != self.opacity:     # re-drawing a faded stroke
            self._fade(max(0, f0 - 1), self._alpha, ease="step")
            self._fade(f0, self.opacity, ease="step")
        for cu in curves:
            hold(cu, "bevel_factor_end", f0)
            key(cu, "bevel_factor_end", f0, 0.0, ease)
            key(cu, "bevel_factor_end", grow, 1.0, ease)
        tips = [(t, f0) for t in starts] + [(t, max(f0 + 1, grow - 3)) for t in ends]
        for tip, on in tips:
            if tip is not None:
                done = on + 3 if tip in starts else grow
                self._visible(on, True, [tip])
                hold(tip, "scale", f0)                                   # a re-draw starts tipless
                key(tip, "scale", f0, (0.001,) * 3, "step")
                key(tip, "scale", on, (0.001,) * 3, "linear")
                key(tip, "scale", done, (1, 1, 1), ease)
        if self.label is not None:
            self.label._visible(grow, True)
            self.label._fade(grow, 0.0)
            self.label._fade(max(grow + 1, f1), 1.0, ease=ease)
        self._alpha = self.opacity


class Line(Stroke):
    """A line from a to b that draws itself from a.
    a, b: points or Dots. With Dots, the ends stay on them when they move (a straight line
    without tips; arrows and bent lines keep the shape they were built with).
    tips: None, 'end', 'start' or 'both'. bend: degrees of arc, + bulges to the left of a -> b.
    label: LaTeX beside the middle (direction 'u', 'd', 'l', 'r', 'ur'...)."""

    def __init__(self, a, b, color=None, stroke=None, tips=None, bend=0.0, label=None, direction="u",
                 label_size=None, normal=None, theme=DEFAULT, parent=None, name="Line", camera=None, glow=None):
        stroke = stroke or theme.stroke * theme.plot_stroke
        super().__init__(name, color or theme.text, stroke, theme, parent, glow)
        self.ends = (a, b)
        pa, pb = _point(a), _point(b)
        n = V(normal).normalized() if normal is not None else SCREEN
        chord = pb - pa
        L = chord.length
        arc = L if abs(bend) < 1e-6 else L * math.radians(abs(bend)) / (2 * math.sin(math.radians(abs(bend)) / 2))
        tl = min(stroke * 14, arc * 0.35)              # tip length (short arrows get short tips)
        back = tl                                      # the shaft stops where a tip's cone begins, so a
        self.back = back                               # see-through arrow shows no brighter overlap there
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
                                label_size or theme.label_size * 0.8, camera, camera is None)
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
                 normal=None, glow=None):
        super().__init__(start, end, color=color or theme.color(1), stroke=stroke, tips=tips, bend=bend,
                         normal=normal, theme=theme, parent=parent, name="Arrow", glow=glow)
        if label:                                     # labels sit at the tip, as before
            from .shapes import _label
            size = label_size or theme.label_size * 0.8
            self.label = _label(self, label, _point(end), 0.1, direction, self.color, theme, size,
                                camera, flat)


class Arc(Stroke):
    """Part of a circle around centre, drawn counterclockwise (as seen by the viewer) from angle
    start (degrees, 0 = right) through angle degrees. tips: as for Line (an arc-shaped arrow)."""

    def __init__(self, centre=(0, 0, 0), radius=1.0, start=0.0, angle=90.0, color=None, stroke=None,
                 tips=None, normal=None, theme=DEFAULT, parent=None, name="Arc", glow=None):
        stroke = stroke or theme.stroke * theme.plot_stroke
        super().__init__(name, color or theme.text, stroke, theme, parent, glow)
        c = _point(centre)
        n = V(normal).normalized() if normal is not None else SCREEN
        right = V((1, 0, 0)) if abs(n.x) < 0.9 else V((0, 1, 0))
        right = (right - n * right.dot(n)).normalized()
        up = V((0, 0, 1)) if normal is None else n.cross(right)     # screen plane: up is +Z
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
                 right_angle=True, theme=DEFAULT, parent=None, camera=None):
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
            t = Tex(label, height=size, color=self.color, theme=theme.graph)
            # beside the mark, along the bisector, clear of it by the label's own size
            t.root.location = pb + bis * (reach + 0.12 + max(t.width, t.height) / 2)
            if camera is not None:                    # 3D: keep facing the camera
                t.face_camera(camera, priority=2)
            self.adopt(t)
            self.label = t


class Vector(Arrow):
    r"""An arrow standing for a vector, from start (default the origin) to end.
        u = Vector((3, 0, 1), label=r"\vec u")      # or, on axes: ax.vector(3, 1)
        self.play(Create(u.components(labels=("u_x", "u_y"))))
        self.play(HeadToTail(v, u))                     # v slides so it starts at u's tip
        self.play(Create(u.plus(v, label=r"\vec u + \vec v")))
    start / end are kept up to date (relative to the parent) as the vector is moved."""

    def __init__(self, end, start=(0, 0, 0), color=None, stroke=None, label=None, direction="ur",
                 label_size=None, theme=DEFAULT, parent=None, camera=None, flat=True):
        super().__init__(start, end, color=color, stroke=stroke, label=label, direction=direction,
                         label_size=label_size, theme=theme, parent=parent, camera=camera, flat=flat)
        self.start, self.end = V(start), V(end)
        self.parent, self.camera, self.flat = parent, camera, flat

    def components(self, labels=None, color=None, arrows=True, label_size=None, directions=None):
        """The parts along each axis, from the start: along x first, then y (then z in 3D).
        Component arrows, or arrows=False for dashed lines. labels: one LaTeX per part (or None);
        the x label sits toward the vector (clear of axis numbers), the others away from it;
        directions: your own, one per part ('u', 'd', 'l', 'r'...)."""
        s, e = self.start, self.end
        corners = [s, V((e.x, s.y, s.z)), V((e.x, e.y, s.z)), e]
        parts, texts = [], []
        color = color or self.color
        k = 0
        for a, b in zip(corners, corners[1:]):
            if (b - a).length < 1e-6:
                continue
            if arrows:
                m = Arrow(a, b, color=color, stroke=self.stroke * 0.8, theme=self.theme, parent=self.parent)
            else:
                from .shapes import DashedLine
                m = DashedLine(a, b, color=color, theme=self.theme, parent=self.parent, glow=self.theme.plot_glow * 0.7)
            parts.append(m)
            text = labels[k] if labels and k < len(labels) else None
            k += 1
            if text:
                along = max(range(3), key=lambda i: abs((b - a)[i]))
                up = e.z >= s.z if abs(e.z - s.z) > 1e-6 else e.y >= s.y
                if directions and k - 1 < len(directions):
                    d = directions[k - 1]
                elif along == 0:
                    d = "u" if up else "d"                 # toward the vector
                else:
                    d = "r" if e.x >= s.x else "l"         # away from the vector
                texts.append((text, (a + b) / 2, d))
        return Components(parts, texts, color, self.theme, self.parent, label_size, self.camera, self.flat)

    def plus(self, other, color=None, label=None, direction="ur", label_size=None):
        """The sum of this vector and other, drawn from this one's start."""
        end = self.start + (self.end - self.start) + (other.end - other.start)
        w = Vector(end, start=self.start, color=color or self.theme.highlight_color, label=label,
                   direction=direction, label_size=label_size, theme=self.theme, parent=self.parent,
                   camera=self.camera, flat=self.flat)
        if hasattr(self, "axes"):
            w.axes = self.axes                 # same coordinates (ApplyMatrix needs them)
        return w


class Components(Mob):
    """The parts of a vector (Vector.components): drawn one after another, labels last."""

    def __init__(self, parts, texts, color, theme, parent, label_size, camera, flat):
        super().__init__("Components")
        if parent is not None:
            self.root.parent = parent
        self.parts = []
        self.lines = parts
        for m in parts:
            self.adopt(m)
        from .shapes import _label
        size = label_size or theme.label_size * 0.7
        self.labels = [_label(self, t, at, 0.1, d, color, theme, size, camera, flat) for t, at, d in texts]

    def create(self, f0, f1, ease):
        n = len(self.lines)
        draw = f0 + max(n, round((f1 - f0) * (0.75 if self.labels else 1.0)))
        for i, m in enumerate(self.lines):
            m.create(f0 + round((draw - f0) * i / n), f0 + round((draw - f0) * (i + 1) / n), ease)
        for t in self.labels:
            t._visible(draw, True)
            t._fade(draw, 0.0)
            t._fade(max(draw + 1, f1), 1.0, ease=ease)
        self._alpha = 1.0


# ------------------------------------------------------------------ paths and arrows that follow
def smooth(points, per=16):
    """A smooth curve through points (Catmull-Rom): per samples between each pair."""
    P = [V(p) for p in points]
    if len(P) < 3:
        return P
    ext = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for k in range(per):
            t = k / per
            t2, t3 = t * t, t * t * t
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (3 * p1 - p0 - 3 * p2 + p3) * t3))
    out.append(P[-1])
    return out


class Path(Stroke):
    """A smooth route through points (a winding path, a trail). Create draws it from its start;
    Walk(mob, path) moves something along it and draws it in step.
        trail = Path([(0, -0.02, 0), (1, -0.02, 2), (3, -0.02, 1)], color="#8FA0B4", stroke=0.03, glow=1.0)"""

    def __init__(self, points, color=None, stroke=None, smoothness=16, theme=DEFAULT, parent=None, name="Path",
                 glow=None):
        super().__init__(name, color or theme.text, stroke or theme.stroke, theme, parent, glow)
        self._build(smooth(points, smoothness) if smoothness else [V(p) for p in points])
        lengths = [0.0]
        for a, b in zip(self.points, self.points[1:]):
            lengths.append(lengths[-1] + (b - a).length)
        self.lengths = lengths

    @property
    def length(self):
        return self.lengths[-1]

    def at(self, fraction):
        """The point that far along the path, by length (0 = start, 1 = end)."""
        s = max(0.0, min(1.0, fraction)) * self.length
        for i in range(1, len(self.lengths)):
            if self.lengths[i] >= s or i == len(self.lengths) - 1:
                seg = self.lengths[i] - self.lengths[i - 1]
                t = 0.0 if seg < 1e-9 else (s - self.lengths[i - 1]) / seg
                return self.points[i - 1].lerp(self.points[i], min(1.0, t))
        return self.points[-1].copy()


class LiveArrow(Arrow):
    """An arrow whose start and end can move freely every frame (e.g. from a fixed place to someone
    walking about): Track(arrow, a, b) keys it. It shrinks its tip when short and vanishes at zero length.
        d = LiveArrow(color="#2BD4EE")
        self.play(Track(d, mailbox, walker), Walk(walker, path), duration=6)"""

    def __init__(self, color=None, stroke=None, theme=DEFAULT, parent=None, glow=None):
        self.L0 = 4.0
        super().__init__((0, 0, 0), (self.L0, 0, 0), color=color, stroke=stroke, theme=theme, parent=parent,
                         glow=glow)
        self.tl = self.tip_end["length"]
        self._angle = None

    def set(self, frame, a, b):
        """Key the arrow to run from a to b at frame."""
        a, b = V(a), V(b)
        d = b - a
        d.y = 0.0
        L = d.length
        ang = math.atan2(d.z, d.x) if L > 1e-6 else (self._angle or 0.0)
        if self._angle is not None:                       # no spin when the angle wraps round
            while ang - self._angle > math.pi:
                ang -= 2 * math.pi
            while ang - self._angle < -math.pi:
                ang += 2 * math.pi
        self._angle = ang
        k = min(1.0, L / (self.tl / 0.35))                  # short arrows get short tips
        key(self.root, "location", frame, a, "linear")
        key(self.root, "rotation_euler", frame, (0, -ang, 0), "linear")
        shaft = max(L - self.back * k, 1e-4)
        key(self.obj, "scale", frame, (shaft / (self.L0 - self.back), 1, 1), "linear")
        key(self.tip_end, "location", frame, (L - self.tl * k, 0, 0), "linear")
        key(self.tip_end, "scale", frame, (max(k, 1e-3),) * 3, "linear")
