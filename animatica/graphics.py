"""Flat graphic pieces for story and explainer scenes (maps, diagrams): filled shapes with rounded
corners, cards with a title and a value, simple icons, a map pin, pulse rings, a wedge.

Everything lies in the screen plane (XZ, seen from -Y), in flat colours (no glow: glow is for graphs).
Shapes stack by depth: give each mob a layer (depth=, smaller = nearer the camera), e.g.
    map 0, roads -0.01, strokes -0.05, icons -0.3, cards -0.4, text in front of its card.

    home = icon("home").move_to((-4, -0.3, -3.5))
    self.play(PopIn(home), duration=0.6)                   # overshoots a little, then settles
    card = Card("Distance", "5 km").move_to((-1, -0.4, 1))
    self.play(PopIn(card))
    pin = Pin().move_to((4, -0.35, 3.1))
    self.play(Drop(pin), duration=0.6)                     # falls in and bounces
    self.play(Create(Pulse((4, -0.34, 2.5), 0.6)), duration=1.2)
"""
import math

import bpy
from mathutils import Vector

from .animations import Animation
from .keys import key, value_at
from .materials import alpha_socket, blend_smoothly, make
from .mob import Mob
from .theme import DEFAULT


# ------------------------------------------------------------------ outlines (2D points)
def rounded_rect(w, h, r=0.15, n=6, cx=0.0, cy=0.0):
    """Corner points of a w x h rectangle with rounded corners (radius r), centred on (cx, cy)."""
    r = min(r, w / 2, h / 2)
    pts = []
    for (x, y, a0) in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
                       (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + x + r * math.cos(a), cy + y + r * math.sin(a)))
    return pts


def circle(r, n=48, cx=0.0, cy=0.0):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def _hex_or_name(c, theme):
    if c == "highlight":
        return theme.highlight_color
    return theme.named.get(c, c) if isinstance(c, str) else c


def flat_material(name, color, opacity=1.0, theme=DEFAULT):
    """Unlit colour exactly as given (no glow), blended so it can be see-through and fade."""
    m = make(name, _hex_or_name(color, theme), look="flat", alpha=opacity)
    blend_smoothly(m)
    m["opacity"] = opacity
    return m


# ------------------------------------------------------------------ shapes
class Shape(Mob):
    """Flat filled pieces stacked in order (later pieces in front). Each piece is
    (points, colour[, opacity]) for a polygon, or ("ring", r_in, r_out, colour[, opacity]).
    depth: the layer of the whole shape (see the module notes)."""

    def __init__(self, pieces, depth=0.0, name="Shape", theme=DEFAULT):
        super().__init__(name)
        self.theme = theme
        self.root.location.y = depth
        self.pieces = []
        for i, piece in enumerate(pieces):
            if piece[0] == "ring":
                _, r0, r1, color, *rest = piece
                verts, faces = _ring(r0, r1)
            else:
                pts, color, *rest = piece
                verts = [(x, 0.0, z) for x, z in pts]
                faces = [list(range(len(pts)))]
            opacity = rest[0] if rest else 1.0
            me = bpy.data.meshes.new(name)
            me.from_pydata(verts, [], faces)
            ob = bpy.data.objects.new(name, me)
            bpy.context.scene.collection.objects.link(ob)
            ob.location.y = -0.002 * i                       # each piece just in front of the last
            self._add(ob, flat_material(f"{name}.{i}", color, opacity, theme))
            self.pieces.append(ob)

    def _fade(self, frame, value, mats=None, ease="smooth"):
        """Fades keep each piece's own opacity (value 1 = as built)."""
        for m in mats or self.mats:
            key(alpha_socket(m), "default_value", frame, value * m.get("opacity", 1.0), ease)
        if mats is None:
            self._alpha = value

    def alpha_now(self):
        return 1.0 if self._alpha is None else self._alpha


def _ring(r0, r1, n=64):
    verts, faces = [], []
    for k in range(n):
        a = 2 * math.pi * k / n
        verts += [(r0 * math.cos(a), 0.0, r0 * math.sin(a)), (r1 * math.cos(a), 0.0, r1 * math.sin(a))]
    for k in range(n):
        a, b = 2 * k, 2 * ((k + 1) % n)
        faces.append([a, b, b + 1, a + 1])
    return verts, faces


def RoundedRect(w, h, color, r=0.15, opacity=1.0, depth=0.0, theme=DEFAULT):
    return Shape([(rounded_rect(w, h, r), color, opacity)], depth=depth, name="Rect", theme=theme)


def Wedge(centre, radius, start, angle, color, opacity=0.2, depth=-0.05, theme=DEFAULT):
    """A filled slice of a circle around centre, from angle start (degrees, 0 = right,
    counterclockwise) through angle degrees, e.g. the inside of an angle mark."""
    n = max(6, int(abs(angle) / 2))
    pts = [(0.0, 0.0)] + [(radius * math.cos(math.radians(start + angle * k / n)),
                           radius * math.sin(math.radians(start + angle * k / n))) for k in range(n + 1)]
    s = Shape([(pts, color, opacity)], depth=depth, name="Wedge", theme=theme)
    s.root.location.x, s.root.location.z = centre[0], centre[-1]
    return s


# ------------------------------------------------------------------ cards
class Card(Shape):
    """A rounded card with a small title above a larger value, e.g. Card("Distance", "5 km").
    Both are text (use \\(...\\) for maths). The card sizes itself to the text."""

    def __init__(self, title, value, title_size=0.34, value_size=0.62, pad=0.32, color=None, border=None,
                 title_color=None, value_color=None, depth=-0.4, theme=DEFAULT):
        from .tex import Tex
        t = Tex(title, height=title_size, color=title_color or theme.named.get("muted", "#9AA3B2"),
                theme=theme, math=False)
        v = Tex(value, height=value_size, color=value_color or theme.text, theme=theme, math=False)
        gap = title_size * 0.35
        w = max(t.width, v.width) + 2 * pad
        h = t.height + v.height + gap + 2 * pad
        r = min(0.22, h * 0.25)
        b = 0.035
        super().__init__([(rounded_rect(w + 2 * b, h + 2 * b, r + b), border or "#2E3542"),
                          (rounded_rect(w, h, r), color or "#1A1F27")], depth=depth, name="Card", theme=theme)
        top = h / 2 - pad
        t.root.location = (-w / 2 + pad + t.width / 2, -0.01, top - t.height / 2)
        v.root.location = (-w / 2 + pad + v.width / 2, -0.01, top - t.height - gap - v.height / 2)
        self.title, self.value = t, v
        self.adopt(t)
        self.adopt(v)
        self.width, self.height = w, h

    def _fade(self, frame, value, mats=None, ease="smooth"):
        """Dimmed (FadeTo 0.3), the text and rim fade but the card stays solid, so nothing behind
        shows through; it goes see-through only in the last quarter of a fade out."""
        if mats is not None:
            return super()._fade(frame, value, mats, ease)
        fill = self.mats[1]
        super()._fade(frame, value, [m for m in self.mats if m is not fill], ease)
        key(alpha_socket(fill), "default_value", frame, min(1.0, 4 * value) * fill.get("opacity", 1.0), ease)
        self._alpha = value


# ------------------------------------------------------------------ dials
def _bar(a, r0, r1, w):
    """A thin bar along the ray at angle a (degrees), from radius r0 to r1, w wide."""
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    px, pz = -s * w / 2, c * w / 2
    return [(c * r0 + px, s * r0 + pz), (c * r1 + px, s * r1 + pz), (c * r1 - px, s * r1 - pz),
            (c * r0 - px, s * r0 - pz)]


class Gauge(Shape):
    """A speedometer-style dial: ticks and numbers around an arc, a needle, and a digital readout.

        g = Gauge(max=120, unit="km/h").move_to((-4, -0.3, 0.5))
        self.play(PopIn(g))
        self.play(GaugeTo(g, 60), duration=1.5)      # the needle swings and the readout counts

    max / step: the scale and its numbered ticks (minor: ticks per step); start / end: where the scale
    begins and ends, in degrees (0 = right, counterclockwise); decimals: of the readout."""

    def __init__(self, max=120, step=20, minor=2, radius=2.0, value=0.0, unit="km/h", start=210.0, end=-30.0,
                 decimals=0, color="#EEF1F5", muted="#8C95A4", face="#1A1F27", rim="#2E3542", needle="#EEF1F5",
                 depth=-0.3, theme=DEFAULT):
        from .tex import Tex
        from .counter import Number
        R = radius
        self.max, self.start, self.end = max, start, end
        pieces = [(circle(R + 0.06 * R), rim), (circle(R), face)]
        n = int(round(max / step * minor))
        for k in range(n + 1):
            major = k % minor == 0
            a = self._angle(max * k / n)
            pieces.append((_bar(a, R * (0.78 if major else 0.84), R * 0.92, R * (0.03 if major else 0.016)),
                           color if major else muted))
        super().__init__(pieces, depth=depth, name="Gauge", theme=theme)
        for k in range(0, n + 1, minor):
            v = max * k / n
            a = math.radians(self._angle(v))
            t = Tex(f"{v:g}", height=0.15 * R, color=muted, theme=theme, math=False)
            t.root.location = (0.62 * R * math.cos(a), -0.012, 0.62 * R * math.sin(a))
            self.adopt(t)
        self.needle = Shape([(_bar(0, -0.14 * R, 0.86 * R, 0.045 * R), needle), (circle(0.08 * R), needle),
                             (circle(0.035 * R), face)], name="Needle", theme=theme)
        self.needle.root.location = (0, -0.02, 0)
        self.adopt(self.needle)
        self.readout = Number(value, decimals=decimals, height=0.34 * R, color=color, theme=theme)
        self.readout.root.location = (0, -0.012, -0.42 * R)
        self.adopt(self.readout)
        self.unit = None
        if unit:
            self.unit = Tex(unit, height=0.13 * R, color=muted, theme=theme, math=False)
            self.unit.root.location = (0, -0.012, -0.66 * R)
            self.adopt(self.unit)
        self.value = value
        self.needle.root.rotation_euler.y = -math.radians(self._angle(value))

    def _angle(self, v):
        return self.start + (self.end - self.start) * v / self.max

    def _visible(self, frame, on, parts=None):
        if parts is not None:
            return super()._visible(frame, on, parts)
        digits = set(self.readout.slots.values()) | set(self.readout.parts)
        super()._visible(frame, on, [p for p in self.parts if p not in digits])
        self.readout._visible(frame, on)


class GaugeTo(Animation):
    """Swing a Gauge's needle to value while its readout counts there, in step."""

    def __init__(self, gauge, value, **kw):
        super().__init__(gauge, **kw)
        self.to = value

    def apply(self, scene, f0, f1):
        from .scene import _progress
        g = self.mob
        a = g.value
        for f in range(f0, f1 + 1):
            p = _progress(f0, f1, self.ease, f)
            v = self.to if f == f1 else a + (self.to - a) * p
            key(g.needle.root, "rotation_euler", f, (0, -math.radians(g._angle(v)), 0), "linear")
            g.readout.set(f, v)
        g.value = self.to


class Compass(Shape):
    """A flat compass: a ring with N, E, S, W and small ticks between. Its centre is its position."""

    def __init__(self, radius=1.6, color="#EEF1F5", muted="#8C95A4", face="#1A1F27", rim="#2E3542", north=None,
                 depth=-0.3, theme=DEFAULT):
        from .tex import Tex
        R = radius
        pieces = [(circle(R + 0.06 * R), rim), (circle(R), face)]
        for k in range(16):
            a = 90 - k * 22.5
            major = k % 4 == 0
            pieces.append((_bar(a, R * (0.8 if major else 0.86), R * 0.94, R * (0.03 if major else 0.015)),
                           color if major else muted))
        pieces.append((circle(0.04 * R), muted))
        super().__init__(pieces, depth=depth, name="Compass", theme=theme)
        self.letters = {}
        for name, a in (("N", 90), ("E", 0), ("S", -90), ("W", 180)):
            t = Tex(name, height=0.2 * R, color=(north or color) if name == "N" else color, theme=theme, math=False)
            t.root.location = (0.62 * R * math.cos(math.radians(a)), -0.012, 0.62 * R * math.sin(math.radians(a)))
            self.adopt(t)
            self.letters[name] = t


# ------------------------------------------------------------------ icons
def _glyph_home(s):
    house = [(-0.42 * s, -0.40 * s), (0.42 * s, -0.40 * s), (0.42 * s, 0.10 * s), (0.0, 0.46 * s),
             (-0.42 * s, 0.10 * s)]
    door = [(-0.11 * s, -0.40 * s), (0.11 * s, -0.40 * s), (0.11 * s, -0.06 * s), (-0.11 * s, -0.06 * s)]
    return house, door


def _glyph_mailbox(s):
    post = [(-0.05 * s, -0.46 * s), (0.05 * s, -0.46 * s), (0.05 * s, -0.06 * s), (-0.05 * s, -0.06 * s)]
    box = [(-0.36 * s, -0.08 * s), (0.36 * s, -0.08 * s), (0.36 * s, 0.14 * s)]
    for k in range(13):                                       # an arched top
        a = math.pi * k / 12
        box.append((0.36 * s * math.cos(a), 0.14 * s + 0.2 * s * math.sin(a)))
    box.append((-0.36 * s, 0.14 * s))
    slot = [(-0.2 * s, 0.06 * s), (0.2 * s, 0.06 * s), (0.2 * s, 0.11 * s), (-0.2 * s, 0.11 * s)]
    pole = [(0.24 * s, 0.1 * s), (0.29 * s, 0.1 * s), (0.29 * s, 0.46 * s), (0.24 * s, 0.46 * s)]
    banner = [(0.29 * s, 0.32 * s), (0.46 * s, 0.32 * s), (0.46 * s, 0.46 * s), (0.29 * s, 0.46 * s)]
    return post, box, slot, pole, banner


def _glyph_store(s):
    body = [(-0.40 * s, -0.42 * s), (0.40 * s, -0.42 * s), (0.40 * s, 0.06 * s), (-0.40 * s, 0.06 * s)]
    awning = [(0.48 * s, 0.42 * s), (-0.48 * s, 0.42 * s)]   # top edge, then a scalloped hem left to right
    bumps = 3
    for k in range(bumps):
        x0 = -0.48 * s + 0.96 * s * k / bumps
        x1 = -0.48 * s + 0.96 * s * (k + 1) / bumps
        cx, rr = (x0 + x1) / 2, (x1 - x0) / 2
        for j in range(9):
            a = math.pi + math.pi * j / 8                     # lower half circle: a bump hanging down
            awning.append((cx + rr * math.cos(a), 0.16 * s + rr * math.sin(a)))
    door = [(-0.12 * s, -0.42 * s), (0.12 * s, -0.42 * s), (0.12 * s, -0.08 * s), (-0.12 * s, -0.08 * s)]
    return body, awning, door


def _glyph_worker(s):
    """A worker in a hard hat, front view: helmet (dome and brim), face, shoulders."""
    dome = [(0.0, 0.17 * s)] + [(0.27 * s * math.cos(math.pi * k / 16), 0.17 * s + 0.24 * s * math.sin(math.pi * k / 16))
                                for k in range(17)]
    brim = rounded_rect(0.66 * s, 0.08 * s, 0.04 * s, cy=0.15 * s)
    face = circle(0.2 * s, cy=0.02 * s)
    body = rounded_rect(0.74 * s, 0.4 * s, 0.17 * s, cy=-0.3 * s)
    return dome, brim, face, body


def icon(kind, radius=0.55, color="#262C36", ring="#3A4352", glyph="#EEF1F5", accent="#9DB0C8", depth=-0.3,
         theme=DEFAULT):
    """A round map badge with a white glyph: kind 'home', 'store', 'mailbox' (red flag by default) or
    'worker' (a hard hat, amber by default).
    color: badge, ring: its rim, glyph: the drawing, accent: the store's awning (default glyph)."""
    pieces = [(circle(radius + 0.05), ring), (circle(radius), color)]
    s = radius * 1.05
    if kind == "home":
        house, door = _glyph_home(s)
        pieces += [(house, glyph), (door, color)]
    elif kind == "store":
        body, awning, door = _glyph_store(s)
        pieces += [(body, glyph), (awning, accent or glyph), (door, color)]
    elif kind == "mailbox":
        post, box, slot, pole, banner = _glyph_mailbox(s)
        flag = accent if accent != "#9DB0C8" else "#EF476F"          # a red flag unless told otherwise
        pieces += [(post, glyph), (box, glyph), (slot, color), (pole, flag), (banner, flag)]
    elif kind == "worker":
        dome, brim, face, body = _glyph_worker(s)
        hat = accent if accent != "#9DB0C8" else "#F2B544"            # a yellow hard hat unless told otherwise
        pieces += [(body, glyph), (face, glyph), (dome, hat), (brim, hat)]
    else:
        raise ValueError(f"unknown icon {kind!r}: 'home', 'store', 'mailbox' or 'worker'")
    return Shape(pieces, depth=depth, name=kind.capitalize(), theme=theme)


def person(size=0.62, color="#EEF1F5", shadow=0.3, depth=-0.32, theme=DEFAULT):
    """A small 2D person (a pictogram), standing with its feet at its position: for walks on a map or
    a grid. size: its height. Walk(p, path, bob=0.03) moves it with a little step."""
    h = size
    head = circle(0.11 * h, cy=0.86 * h)
    body = rounded_rect(0.3 * h, 0.4 * h, 0.12 * h, cy=0.52 * h)
    legs = [rounded_rect(0.11 * h, 0.36 * h, 0.05 * h, cx=-0.075 * h, cy=0.18 * h),
            rounded_rect(0.11 * h, 0.36 * h, 0.05 * h, cx=0.075 * h, cy=0.18 * h)]
    arms = [rounded_rect(0.08 * h, 0.34 * h, 0.04 * h, cx=-0.2 * h, cy=0.52 * h),
            rounded_rect(0.08 * h, 0.34 * h, 0.04 * h, cx=0.2 * h, cy=0.52 * h)]
    foot = [(x * 1.0, z * 0.32) for x, z in circle(0.26 * h)]  # a soft shadow under the feet
    pieces = [(foot, "#000000", shadow)] + [(p, color) for p in legs + arms + [body, head]]
    return Shape(pieces, depth=depth, name="Person", theme=theme)


def _segment(a, b, w):
    """A bar w wide from point a to point b."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz) or 1.0
    px, pz = -dz / L * w / 2, dx / L * w / 2
    return [(a[0] + px, a[1] + pz), (b[0] + px, b[1] + pz), (b[0] - px, b[1] - pz), (a[0] - px, a[1] - pz)]


def crate(size=1.1, wood="#B7834B", frame="#8A5D31", seam="#6E4825", shadow=0.35, depth=-0.3, theme=DEFAULT):
    """A wooden crate seen from above: a frame round a plank lid with a diagonal brace, and a soft
    shadow. Its centre is its position; size: its width."""
    h, f = size / 2, size * 0.1                                 # half width, frame width
    i = h - f                                                   # half width of the lid inside the frame
    lid = rounded_rect(2 * i, 2 * i, size * 0.02)
    seams = [rounded_rect(2 * i, size * 0.025, 0.0, cy=y) for y in (-i / 3, i / 3)]   # three planks
    brace = _segment((-i + f * 0.3, -i + f * 0.3), (i - f * 0.3, i - f * 0.3), f * 0.9)
    pieces = [(rounded_rect(size * 1.04, size * 1.04, size * 0.08, cx=size * 0.05, cy=-size * 0.06), "#000000",
               shadow),
              (rounded_rect(size, size, size * 0.05), frame), (lid, wood)]
    pieces += [(sm, seam) for sm in seams] + [(brace, frame)]
    return Shape(pieces, depth=depth, name="Crate", theme=theme)


class Pin(Shape):
    """A map pin whose point is at its position (move_to the spot it marks)."""

    def __init__(self, size=0.9, color="red", dot="#FFFFFF", depth=-0.35, theme=DEFAULT):
        R, h = 0.32 * size, 0.78 * size              # head radius, tip-to-centre height
        g = math.acos(R / h)
        a0, a1 = -math.pi / 2 + g, 3 * math.pi / 2 - g
        outline = [(0.0, 0.0)] + [(R * math.cos(a0 + (a1 - a0) * k / 40), h + R * math.sin(a0 + (a1 - a0) * k / 40))
                                  for k in range(41)]
        super().__init__([(outline, color), (circle(R * 0.42, cy=h), dot)], depth=depth, name="Pin", theme=theme)


def car(length=0.95, width=0.5, color="#F2F4F7", glass="#2A313D", beam="#FFE08A", depth=-0.32,
        theme=DEFAULT):
    """A car seen from above, facing +x (rotate it to the road), with soft headlight beams."""
    L, W = length, width
    beams = []
    for side in (1, -1):
        y = side * W * 0.3
        for reach, spread, op in ((0.9, 0.30, 0.07), (0.65, 0.20, 0.09), (0.4, 0.12, 0.12)):   # soft: fades out
            beams.append(([(L / 2 - 0.02, y), (L / 2 + reach, y + side * spread), (L / 2 + reach, y - side * spread * 0.35)],
                          beam, op))
    pieces = beams + [
        (rounded_rect(L, W, 0.15), color),
        ([(L * 0.12, W * 0.36), (L * 0.30, W * 0.30), (L * 0.30, -W * 0.30), (L * 0.12, -W * 0.36)], glass),
        ([(-L * 0.38, W * 0.32), (-L * 0.26, W * 0.34), (-L * 0.26, -W * 0.34), (-L * 0.38, -W * 0.32)], glass),
    ]
    return Shape(pieces, depth=depth, name="Car", theme=theme)


# ------------------------------------------------------------------ animations
class PopIn(Animation):
    """Appear by growing from nothing, a little past full size, then settling (and fading in)."""

    def __init__(self, mob, overshoot=1.12, **kw):
        super().__init__(mob, **kw)
        self.overshoot = overshoot

    def apply(self, scene, f0, f1):
        m = self.mob
        full = value_at(m.root, "scale", f0)
        peak = f0 + max(1, round((f1 - f0) * 0.6))
        m._visible(f0, True)
        m._fade(f0, 0.0)
        m._fade(f0 + max(1, round((f1 - f0) * 0.35)), 1.0)
        key(m.root, "scale", f0, full * 0.001, "smooth")
        key(m.root, "scale", peak, full * self.overshoot, "smooth")
        key(m.root, "scale", f1, full, "smooth")
        m.root.scale = full


class Drop(Animation):
    """Fall into place from above and bounce once (a map pin landing)."""

    def __init__(self, mob, height=1.4, bounce=0.18, **kw):
        super().__init__(mob, **kw)
        self.height, self.bounce = height, bounce

    def apply(self, scene, f0, f1):
        m = self.mob
        home = value_at(m.root, "location", f0)
        up = Vector((0, 0, 1))
        span = f1 - f0
        land = f0 + max(1, round(span * 0.55))
        top = land + max(1, round(span * 0.2))
        m._visible(f0, True)
        m._fade(f0, 0.0)
        m._fade(f0 + max(1, round(span * 0.2)), 1.0)
        key(m.root, "location", f0, home + up * self.height, "smooth")
        key(m.root, "location", land, home, "linear")        # falling: no slowing before it lands
        key(m.root, "location", top, home + up * self.bounce, "smooth")
        key(m.root, "location", f1, home, "smooth")
        m.root.location = home


class Reshape(Animation):
    """Stretch and move a flat mob until it fills a rectangle of the screen, optionally changing
    colour on the way: a map street becoming a grid line, a bar becoming a divider...

        self.play(Reshape(street, centre=(2, 0), size=(0.012, 9), color="#FFFFFF", glow=0.22))

    centre: (x, z) on screen; size: (width, height) in world units. The mob keeps its depth and
    its turn (a strip turned 90 degrees fills the rectangle lengthwise). color / glow: the colour
    and brightness to end at (glow 1 = exactly the colour; a grid line's is theme.grid_glow)."""

    def __init__(self, mob, centre, size, color=None, glow=None, **kw):
        super().__init__(mob, **kw)
        self.centre, self.size = centre, size
        self.color, self.glow = color, glow

    def _box(self):
        """The mob's outline box in its root's own (unscaled) frame: centre and size in x and z."""
        xs, zs = [], []
        for ob in self.mob.parts:
            if getattr(ob, "type", None) != "MESH":
                continue
            m = ob.matrix_parent_inverse @ ob.matrix_basis      # relative to the root
            for v in ob.data.vertices:
                p = m @ v.co
                xs.append(p.x)
                zs.append(p.z)
        return Vector(((min(xs) + max(xs)) / 2, 0, (min(zs) + max(zs)) / 2)), max(xs) - min(xs), max(zs) - min(zs)

    def apply(self, scene, f0, f1):
        from .theme import rgba
        m = self.mob
        loc = value_at(m.root, "location", f0)
        scale = value_at(m.root, "scale", f0)
        rot = m.root.rotation_euler.to_matrix()
        c, bw, bh = self._box()
        a = m.root.rotation_euler.y                  # flat graphics turn about the view axis
        w, h = self.size
        cw, sw = abs(math.cos(a)), abs(math.sin(a))
        lw, lh = cw * w + sw * h, sw * w + cw * h    # the rectangle measured along the mob's own axes
        new_scale = Vector((lw / max(bw, 1e-9), scale.y, lh / max(bh, 1e-9)))
        off = rot @ Vector((c.x * new_scale.x, 0, c.z * new_scale.z))
        new_loc = Vector((self.centre[0] - off.x, loc.y, self.centre[1] - off.z))
        key(m.root, "location", f0, loc, self.ease)
        key(m.root, "location", f1, new_loc, self.ease)
        key(m.root, "scale", f0, scale, self.ease)
        key(m.root, "scale", f1, new_scale, self.ease)
        m.root.location, m.root.scale = new_loc, new_scale
        # the end colour times its brightness, so the change runs one way (never brighter on the way)
        if self.color is None and self.glow is None:
            return
        g = 1.0 if self.glow is None else self.glow
        base = rgba(self.color) if self.color is not None else None
        for mat in m.mats:
            b = mat.node_tree.nodes["Principled BSDF"]
            ek = "Emission Color" if "Emission Color" in b.inputs else "Emission"
            col, s = b.inputs[ek], b.inputs["Emission Strength"]
            c0 = tuple(col.default_value)
            c1 = base if base is not None else c0
            dim = min(g, 1.0)
            key(col, "default_value", f0, c0, self.ease)
            key(col, "default_value", f1, (c1[0] * dim, c1[1] * dim, c1[2] * dim, c1[3]), self.ease)
            key(s, "default_value", f0, s.default_value, self.ease)
            key(s, "default_value", f1, s.default_value * max(g, 1.0), self.ease)


class Pulse(Shape):
    """Soft rings that spread out from a point once and fade (Create plays it)."""

    def __init__(self, centre, radius=0.6, color="red", rings=2, width=0.06, opacity=0.6, spread=2.6,
                 theme=DEFAULT):
        super().__init__([("ring", radius - width / 2, radius + width / 2, color, opacity) for _ in range(rings)],
                         depth=centre[1], name="Pulse", theme=theme)
        self.root.location = Vector(centre)
        self.spread = spread
        for ob in self.pieces:
            ob["home_scale"] = 1.0

    def create(self, f0, f1, ease):
        n = len(self.pieces)
        lag = round((f1 - f0) * 0.25)
        for i, (ob, m) in enumerate(zip(self.pieces, self.mats)):
            s, e = f0 + i * lag, f1 - (n - 1 - i) * lag
            self._visible(s, True, [ob])
            key(ob, "scale", s, (1, 1, 1), "linear")
            key(ob, "scale", e, (self.spread,) * 3, "smooth")
            a = alpha_socket(m)
            key(a, "default_value", s, m["opacity"], "linear")
            key(a, "default_value", e, 0.0, "smooth")
            self._visible(e + 1, False, [ob])
        self._alpha = 0.0
