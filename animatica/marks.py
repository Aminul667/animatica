"""Marks that point at a term of an equation: a box around it, a line under it, a note with an
arrow. Each attaches to the Tex, so it moves with it; Create draws it, FadeOut removes it.

    eq = Tex(r"\\int_0^1 x^2\\,dx = ?")
    self.play(Create(Box(eq.part("?"))))
    self.play(Create(Underline(eq.part("x^2"))))
    self.play(Create(Note(eq.part("x^2"), "the height", direction="d")))
    self.play(Indicate(eq.part("?")))           # (animations.py) a brief pulse

The colour is the theme's highlight unless given.
"""
import math

import bpy
from mathutils import Vector

from .keys import key
from .materials import make
from .mob import Mob
from .scene import _world
from .shapes import Arrow
from .tex import Tex
from .theme import DEFAULT


def _part(target):
    """A Part from a Part or a whole Tex."""
    return target.part() if isinstance(target, Tex) else target


class _Mark(Mob):
    """A mob attached to a Tex: built in world space now, then parented so it follows the Tex."""

    def _attach(self, tex):
        self.root.parent = tex.root
        self.root.matrix_parent_inverse = _world(tex.root).inverted()

    def _curve(self, splines, color, stroke, theme):
        """One 3D curve (tracable with bevel_factor_end) with a POLY spline per point list."""
        cu = bpy.data.curves.new(self.name, "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = stroke
        cu.bevel_resolution = 3
        cu.use_fill_caps = True
        cu.bevel_factor_mapping_start = cu.bevel_factor_mapping_end = "SPLINE"
        for pts in splines:
            sp = cu.splines.new("POLY")
            sp.points.add(len(pts) - 1)
            for p, co in zip(sp.points, pts):
                p.co = (*co, 1.0)
        ob = bpy.data.objects.new(self.name, cu)
        bpy.context.scene.collection.objects.link(ob)
        mat = make(self.name, color or theme.highlight_color, look=theme.look, glow=theme.plot_glow)
        self._add(ob, mat)
        self.curve = cu
        return ob

    def create(self, f0, f1, ease):
        """Draws itself (every stroke at once, from its start)."""
        self._visible(f0, True)
        key(self.curve, "bevel_factor_end", f0, 0.0, ease)
        key(self.curve, "bevel_factor_end", f1, 1.0, ease)
        self._alpha = 1.0


class Box(_Mark):
    """A rounded box around a term that draws itself: two strokes start at its left side and meet
    on the right.
    pad: space around the ink (x the line height); corner: corner radius (x the line height)."""

    def __init__(self, target, color=None, stroke=None, pad=0.12, corner=0.18, theme=DEFAULT):
        super().__init__("Box")
        part = _part(target)
        c, right, up, hw, hh = part.frame()
        line = part.tex.line * part.tex.root.scale[0]
        normal = right.cross(up)                     # toward the viewer
        stroke = stroke or theme.stroke * 1.2
        # sideways, stay clear of the symbols next to the term (e.g. the = before a ?)
        side = pad * line
        others = [g for g in part.tex.glyphs if g not in part.glyphs]
        if others:
            from .tex import Part
            for g in others:
                gc, _, _, ghw, ghh = Part(part.tex, [g]).frame()
                gx, gy = (gc - c).dot(right), (gc - c).dot(up)
                if abs(gy) < hh + ghh:                       # on the same line
                    room = abs(gx) - ghw - hw                # space between the two
                    if room > 0:
                        side = min(side, max(room / 2 - stroke, 0.08 * line))
        hw, hh = hw + side, hh + pad * line
        r = min(corner * line, hw, hh)
        c = c + normal * 0.004

        def at(x, y):
            return c + right * x + up * y

        def arc(cx, cy, a0, a1, n=8):
            return [at(cx + r * math.cos(a), cy + r * math.sin(a))
                    for a in (a0 + (a1 - a0) * i / n for i in range(n + 1))]

        top = ([at(-hw, 0)] + arc(-hw + r, hh - r, math.pi, math.pi / 2)
               + arc(hw - r, hh - r, math.pi / 2, 0) + [at(hw, 0)])
        bottom = ([at(-hw, 0)] + arc(-hw + r, -hh + r, math.pi, 3 * math.pi / 2)
                  + arc(hw - r, -hh + r, 3 * math.pi / 2, 2 * math.pi) + [at(hw, 0)])
        self._curve([top, bottom], color, stroke, theme)
        self._attach(part.tex)


class Underline(_Mark):
    """A line under a term that draws from left to right.
    gap: space below the ink; extend: how far it reaches past both ends (both x the line height)."""

    def __init__(self, target, color=None, stroke=None, gap=0.12, extend=0.06, theme=DEFAULT):
        super().__init__("Underline")
        part = _part(target)
        c, right, up, hw, hh = part.frame()
        line = part.tex.line * part.tex.root.scale[0]
        y = -hh - gap * line
        w = hw + extend * line
        c = c + right.cross(up) * 0.004
        self._curve([[c + right * -w + up * y, c + right * w + up * y]], color,
                    stroke or theme.stroke * 1.2, theme)
        self._attach(part.tex)


class Note(Mob):
    """A short note beside a term, with an arrow pointing at it. The arrow grows, then the note
    fades in.
    direction: where the note sits, 'u', 'd', 'l', 'r', 'ur', 'ul', 'dr' or 'dl'.
    distance: arrow length (world units). math=False: the note is text (use \\(...\\) for maths)."""

    DIRS = {"ur": (1, 1), "ul": (-1, 1), "dr": (1, -1), "dl": (-1, -1),
            "u": (0, 1), "d": (0, -1), "r": (1, 0), "l": (-1, 0)}

    def __init__(self, target, text, direction="u", distance=0.7, size=None, color=None, math=False,
                 gap=0.1, theme=DEFAULT):
        super().__init__("Note")
        part = _part(target)
        color = color or theme.highlight_color
        c, right, up, hw, hh = part.frame()
        dx, dy = self.DIRS[direction]
        size = size or part.tex.line * part.tex.root.scale[0] * 0.5
        self.text = Tex(text, height=size, color=color, theme=theme, math=math)
        self.text.root.rotation_euler = _world(part.tex.root).to_euler()
        tw, th = self.text.width / 2, self.text.height / 2
        d = (right * dx + up * dy).normalized()
        # arrow: from just off the note's facing edge to just off the term's edge
        end = c + right * dx * hw + up * dy * hh + d * gap
        start = end + d * distance
        self.text.root.location = start + right * dx * (tw + gap * 0.5) + up * dy * (th + gap * 0.5)
        self.arrow = Arrow(start, end, color=color, stroke=theme.stroke * 1.1, theme=theme)
        self.adopt(self.arrow)
        self.adopt(self.text)
        self.root.parent = part.tex.root
        self.root.matrix_parent_inverse = _world(part.tex.root).inverted()

    def create(self, f0, f1, ease):
        mid = f0 + max(2, round((f1 - f0) * 0.55))
        self.arrow.create(f0, mid, ease)
        self.text._visible(mid - 1, True)
        self.text._fade(mid - 1, 0.0)
        self.text._fade(f1, 1.0, ease=ease)
        self._alpha = 1.0
