"""Numbers that change: a value shown with fixed-width digits that Count runs to a new value.

    n = Number(0, decimals=4, height=0.8)          # 0.0000
    self.play(Create(n))
    self.play(Count(n, 1 / 3), duration=3)         # counts up to 0.3333 (animations.py)

Each digit place holds one object per character, and the right one is shown frame by frame
(plain visibility keyframes), so the result stays an ordinary, hand-editable .blend.
"""
import bpy
from mathutils import Vector

from .keys import fcurves, key
from .materials import make
from .mob import Mob
from .tex import ORIENT, _center_origin, _import_glyphs, _line_height, svg_for
from .theme import DEFAULT

CHARS = "0123456789.-"
_FONT = {}


def _font(preamble):
    """The digit glyphs once per preamble: {char: (curve data, width, centre height)}, the digit
    advance, and the space after a non-digit (all in SVG units)."""
    if preamble not in _FONT:
        glyphs = _import_glyphs(svg_for(r"0123456789.{-}", True, preamble))
        if len(glyphs) != len(CHARS):
            raise RuntimeError(f"expected {len(CHARS)} glyphs for the digits, got {len(glyphs)}")
        cs = [sum((g.matrix_world @ Vector(c) for c in g.bound_box), Vector()) / 8 for g in glyphs]
        widths = [g.dimensions.x for g in glyphs]
        base = sum(cs[i].y for i in range(10)) / 10            # digits centred on 0
        chars = {}
        for ch, g, c, w in zip(CHARS, glyphs, cs, widths):
            _center_origin(g)
            data = g.data
            data.fill_mode = "BOTH"
            chars[ch] = (data, w, c.y - base)
            bpy.data.objects.remove(g, do_unlink=True)
        advance = (cs[9].x - cs[0].x) / 9                     # tabular: every digit this wide
        gap = advance - sum(widths[:10]) / 10                  # the space around a digit's ink
        _FONT[preamble] = (chars, advance, gap)
    return _FONT[preamble]


class Number(Mob):
    """A number on screen that Count can change.
    decimals: digits after the point; height: font size (line height, like Tex);
    align: which part sits at the position: 'left', 'center' or 'right'."""

    def __init__(self, value=0.0, decimals=2, height=0.5, color=None, align="center", theme=DEFAULT,
                 orient="screen"):
        super().__init__("Number")
        self.theme, self.decimals, self.align = theme, decimals, align
        self.value = value
        self.chars, self.advance, self.gap = _font(theme.tex_preamble)
        s = height * theme.tex_scale / _line_height(theme.tex_preamble)
        self.root.scale = (s, s, s)
        self.root.rotation_euler = ORIENT[orient]
        self.mat = make("Number", color or theme.text, look=theme.look, glow=theme.text_glow)
        self.mat.surface_render_method = "BLENDED"       # smooth fades, not grainy half-alpha (like Tex)
        self.mats.append(self.mat)
        self.slots = {}                  # (place, char) -> object
        self.state = {}                  # object -> (shown, x) as keyed so far
        self.on = False
        self.text = self.format(value)
        self._first = (value, self.text)                 # the state before any event
        self.events = []                                 # (frame, order, "on" | "value", x): what was keyed
        self._layout(0, keyed=False)

    # ------------------------------------------------------------ layout
    def format(self, v):
        s = f"{v:.{self.decimals}f}"
        return s.lstrip("-") if float(s) == 0 else s          # no "-0.00"

    def _width(self, ch):
        return self.advance if ch.isdigit() else self.chars[ch][1] + self.gap

    @property
    def width(self):
        return sum(self._width(c) for c in self.text) * self.root.scale[0]

    def _slot(self, place, ch):
        o = self.slots.get((place, ch))
        if o is None:
            o = bpy.data.objects.new(f"Number.{place}.{ch}", self.chars[ch][0])
            bpy.context.scene.collection.objects.link(o)
            self._add(o, self.mat)
            self.state[o] = (False, None)
            self.slots[(place, ch)] = o
        return o

    def _places(self):
        total = sum(self._width(c) for c in self.text)
        x = {"left": 0.0, "right": -total}.get(self.align, -total / 2)
        out = {}
        for i, ch in enumerate(self.text):
            w = self._width(ch)
            out[self._slot(i, ch)] = Vector((x + w / 2, self.chars[ch][2], 0))
            x += w
        return out

    def _layout(self, frame, keyed=True):
        want = self._places() if self.on or not keyed else {}
        for o, (shown, x) in list(self.state.items()):
            on = o in want
            if on and want[o] != x:
                if keyed:
                    key(o, "location", frame, want[o], "step")
                    x = want[o].copy()
                else:
                    o.location = want[o]          # not keyed yet: the first showing keys it
            if keyed and on != shown:
                for prop in ("hide_render", "hide_viewport"):
                    setattr(o, prop, not on)
                    o.keyframe_insert(prop, frame=frame)
            self.state[o] = (on if keyed else False, x)

    def next_to(self, tex, gap=0.3):
        """Sit right after a Tex (e.g. "x ="), gap x the line height apart; aligns left."""
        from .scene import _world
        w = _world(tex.root)
        right = (w.to_3x3() @ Vector((1, 0, 0))).normalized()
        line = tex.line * tex.root.scale[0]
        self.align = "left"
        self._layout(0, keyed=False)
        self.root.location = w.to_translation() + right * (tex.width / 2 + gap * line)
        return self

    # ------------------------------------------------------------ keyed state
    # The digits are keyed as a sequence of changes, so they must be keyed in time order. Every
    # change is logged; one that lands before the latest keyed frame (e.g. FadeIn played after a
    # Track that already counted past it) clears the digit keys and replays the log in time order.
    def _visible(self, frame, on, parts=None):
        if parts is not None:
            return super()._visible(frame, on, parts)
        self._event(frame, "on", on)

    def set(self, frame, value):
        """Show value from frame on."""
        self._event(frame, "value", value)

    def _event(self, frame, kind, x):
        late = bool(self.events) and frame < self.events[-1][0]
        self.events.append((frame, len(self.events), kind, x))
        if not late:
            self._apply(frame, kind, x)
            return
        self.events.sort(key=lambda e: (e[0], e[1]))
        for o in self.state:                             # back to as built: hidden, nothing keyed
            for fc in fcurves(o):
                if fc.data_path in ("location", "hide_render", "hide_viewport"):
                    fc.keyframe_points.clear()
            for prop in ("hide_render", "hide_viewport"):
                setattr(o, prop, True)
                o.keyframe_insert(prop, frame=0)
            self.state[o] = (False, None)
        self.on = False
        self.value, self.text = self._first
        for f, _, k, v in self.events:
            self._apply(f, k, v)

    def _apply(self, frame, kind, x):
        if kind == "on":
            self.on = x
            self._layout(frame)
            return
        self.value = x
        text = self.format(x)
        if text != self.text:
            self.text = text
            self._layout(frame)


class Coords(Mob):
    """A coordinate pair "(x, y)" whose numbers Count can change, e.g. a point's label while the axes
    under it move:
        c = Coords(3, 5, decimals=1, height=0.4)                 # (3.0, 5.0)
        self.play(*c.count(0, 2), duration=3)                    # counts to (0.0, 2.0)
    digits: places before the point to leave room for; signed: leave room for a minus sign too.
    column: a column vector [x y] (x above y) instead of "(x, y)".
    The brackets and comma never move."""

    def __init__(self, x=0.0, y=0.0, decimals=1, height=0.4, color=None, digits=1, signed=False, column=False,
                 theme=DEFAULT):
        from .tex import Tex
        super().__init__("Coords")
        sample = ("-" if signed else "") + "0" * digits + ("." + "0" * decimals if decimals else "")
        self.x = Number(x, decimals, height, color, align="center", theme=theme)
        self.y = Number(y, decimals, height, color, align="center", theme=theme)
        w = sum(self.x._width(c) for c in sample) * self.x.root.scale[0]
        if column:
            ph = r"\phantom{" + sample + "}"
            self.frame = Tex(r"\begin{bmatrix}" + ph + r"\\" + ph + r"\end{bmatrix}", height=height,
                             color=color, theme=theme)
            probe = Tex(r"\begin{bmatrix}0\\0\end{bmatrix}", height=height, theme=theme)
            gs = sorted(probe.glyphs, key=lambda g: g.location.x)
            mid = sorted(gs[1:-1], key=lambda g: -g.location.y)          # the two zeros, top first
            ps = probe.root.scale[0]
            rows = [(g.location.y - gs[0].location.y) * ps for g in mid]
        else:
            self.frame = Tex(r"(\phantom{" + sample + r"},\phantom{" + sample + "})", height=height,
                             color=color, theme=theme)
            probe = Tex("(0)", height=height, theme=theme)                # where digits sit against brackets
            ps = probe.root.scale[0]
            rows = [(probe.glyphs[1].location.y - probe.glyphs[0].location.y) * ps]
        for g in probe.glyphs:
            data = g.data
            bpy.data.objects.remove(g, do_unlink=True)
            bpy.data.curves.remove(data)
        bpy.data.objects.remove(probe.root, do_unlink=True)
        self.adopt(self.frame)
        s = self.frame.root.scale[0]
        fg = sorted(self.frame.glyphs, key=lambda g: g.location.x)
        left, right = fg[0], fg[-1]

        def edge(g, side):
            return (g.location.x + side * g.dimensions.x / 2) * s

        if column:
            cx = (edge(left, 1) + edge(right, -1)) / 2
            base = left.location.y * s
            self.x.root.location = (cx, -0.002, base + rows[0])
            self.y.root.location = (cx, -0.002, base + rows[1])
        else:
            z = left.location.y * s + rows[0]
            self.x.root.location = (edge(left, 1) + w / 2 + 0.02 * height, -0.002, z)
            self.y.root.location = (edge(right, -1) - w / 2 - 0.02 * height, -0.002, z)
        self.adopt(self.x)
        self.adopt(self.y)
        self.width, self.height = self.frame.width, self.frame.height

    def count(self, x, y):
        """The two Count animations that run this label to (x, y)."""
        from .animations import Count
        return [Count(self.x, x), Count(self.y, y)]

    def _visible(self, frame, on, parts=None):
        if parts is not None:
            return super()._visible(frame, on, parts)
        self.frame._visible(frame, on)
        self.x._visible(frame, on)
        self.y._visible(frame, on)
