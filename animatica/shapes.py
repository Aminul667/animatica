"""Points, arrows and dashed lines. Positions are local to a parent (usually Axes, via ax.dot,
ax.vector, ax.guides), so they follow the axes when those move.

    p = ax.dot(3, 2, label="P")              # glowing point that pops in, label beside it
    v = ax.vector(2, 1, label=r"\\vec v")    # arrow from the origin that grows out
    g = ax.guides(3, 2)                      # dashed lines from the point to the axes
    self.play(Create(g), Create(p), Create(v))
"""
import bpy
from mathutils import Vector

from .geometry import cone, rod
from .keys import key
from .materials import make
from .mob import Mob
from .tex import Tex
from .theme import DEFAULT

DIRECTIONS = {"ur": (1, 1), "ul": (-1, 1), "dr": (1, -1), "dl": (-1, -1),
              "u": (0, 1), "d": (0, -1), "r": (1, 0), "l": (-1, 0)}


def _label(owner, text, anchor, clearance, direction, color, theme, size, camera=None, flat=True):
    """A Tex beside anchor: direction is a key of DIRECTIONS (screen-wise: right/up = +X/+Z)."""
    t = Tex(text, height=size, color=color, theme=theme, size_by="line")
    dx, dz = DIRECTIONS.get(direction, (1, 1))
    off = Vector((dx * (clearance + t.width / 2), 0, dz * (clearance + t.height / 2)))
    t.root.location = Vector(anchor) + off
    if camera is not None and not flat:
        t.face_camera(camera, priority=2)
    owner.adopt(t)
    return t


def _fade_in(tex, f, f1, ease):
    tex._visible(f, True)
    tex._fade(f, 0.0)
    tex._fade(max(f + 1, f1), 1.0, ease=ease)


class Dot(Mob):
    def __init__(self, position=(0, 0, 0), radius=0.06, color=None, label=None, direction="ur",
                 label_size=None, theme=DEFAULT, parent=None, camera=None, flat=True):
        super().__init__("Dot")
        if parent is not None:
            self.root.parent = parent
        self.root.location = position
        self.color = color or theme.color(1)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, segments=24, ring_count=12)
        bpy.ops.object.shade_smooth()
        self.ball = self._add(bpy.context.active_object, make("Dot", self.color, look=theme.look,
                                                               glow=theme.plot_glow))
        self.label = None
        if label:
            size = label_size or theme.label_size * 0.8
            self.label = _label(self, label, (0, 0, 0), radius + 0.08, direction, self.color, theme, size,
                                camera, flat)

    def create(self, f0, f1, ease):
        """Pops in (slight overshoot), then the label fades in."""
        mid = f0 + max(1, round((f1 - f0) * 0.6))
        self._visible(f0, True, [self.ball])
        key(self.ball, "scale", f0, (0.001,) * 3, ease)
        key(self.ball, "scale", mid, (1.25,) * 3, ease)
        key(self.ball, "scale", f1, (1, 1, 1), ease)
        if self.label:
            _fade_in(self.label, mid, f1, ease)
        self._alpha = 1.0


class Arrow(Mob):
    def __init__(self, start, end, color=None, stroke=None, label=None, direction="ur", label_size=None,
                 theme=DEFAULT, parent=None, camera=None, flat=True):
        super().__init__("Arrow")
        if parent is not None:
            self.root.parent = parent
        start, end = Vector(start), Vector(end)
        self.color = color or theme.color(1)
        stroke = stroke or theme.stroke * theme.plot_stroke
        mat = make("Arrow", self.color, look=theme.look, glow=theme.plot_glow)
        d = (end - start).normalized()
        L = min(stroke * 14, (end - start).length * 0.35)
        self.tip = self._add(cone("ArrowTip", end, d, stroke * 3.2, L), mat)
        self.shaft = self._add(rod("ArrowShaft", start, end - d * L * 0.85, stroke), mat)
        self.label = None
        if label:
            size = label_size or theme.label_size * 0.8
            self.label = _label(self, label, end, 0.1, direction, self.color, theme, size, camera, flat)

    def create(self, f0, f1, ease):
        """The shaft grows from the start; the tip arrives with it."""
        grow = f0 + max(2, round((f1 - f0) * 0.8))
        self._visible(f0, True, [self.shaft])
        key(self.shaft, "scale", f0, (1, 1, 0.001), ease)
        key(self.shaft, "scale", grow, (1, 1, 1), ease)
        tip_on = max(f0 + 1, grow - 3)
        self._visible(tip_on, True, [self.tip])
        key(self.tip, "scale", tip_on, (0.001,) * 3, "linear")
        key(self.tip, "scale", grow, (1, 1, 1), ease)
        if self.label:
            _fade_in(self.label, grow, f1, ease)
        self._alpha = 1.0


class DashedLine(Mob):
    def __init__(self, start, end, color=None, stroke=None, dash=0.1, gap=0.07, theme=DEFAULT, parent=None,
                 glow=None):
        super().__init__("Dashed")
        if parent is not None:
            self.root.parent = parent
        start, end = Vector(start), Vector(end)
        stroke = stroke or theme.stroke * 0.6
        mat = make("Dashed", color or theme.axis, look=theme.look,
                   glow=theme.text_glow * 0.6 if glow is None else glow)
        L = (end - start).length
        d = (end - start).normalized() if L > 1e-9 else Vector((1, 0, 0))
        self.dashes = []
        t = 0.0
        while t < L - 1e-6:
            a, b = start + d * t, start + d * min(t + dash, L)
            if (b - a).length > 1e-4:
                self.dashes.append(self._add(rod("Dash", a, b, stroke, vertices=8), mat))
            t += dash + gap

    def create(self, f0, f1, ease):
        """Dashes appear one after another from the start."""
        n = max(1, len(self.dashes))
        for i, o in enumerate(self.dashes):
            self._visible(f0 + round((f1 - f0) * i / n), True, [o])
        self._alpha = 1.0


class Group(Mob):
    """Several mobs that animate together (e.g. the guide lines of a point)."""

    def __init__(self, *mobs, name="Group", parent=None):
        super().__init__(name)
        if parent is not None:
            self.root.parent = parent
        self.mobs = list(mobs)
        for m in mobs:
            self.adopt(m)

    def create(self, f0, f1, ease):
        for m in self.mobs:
            m.create(f0, f1, ease)
        self._alpha = 1.0
