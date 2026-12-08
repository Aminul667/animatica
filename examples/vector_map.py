"""Part 1: a fixed place, a journey, then distance and direction (a vector on a city map).
22 s, flat 2D, viewed straight from above; frames of the brief converted to seconds (f / 24).

    animatica vector_map.py -qh --fps 24 -p   # 1080p24 as briefed (plain -qh is 1080p60)
    animatica vector_map.py --at 2.9,5.2,12.5,18.2,21.5      (stills)
"""
import math

from animatica import *  # noqa: F403

# a quiet dark map, flat colours, no bloom (nothing here is a graph); clean sans-serif text
DEFAULT.update(font="sans", background="#0E1216", bloom=0.0, vignette=1.0, floor=False)

HOME, STORE = (-4.0, -3.5), (4.0, 2.5)
STREET, MINOR, ROAD, CENTRE, PARK = "#1A2029", "#151A21", "#29303A", "#5C6573", "#15271E"
LABEL, MUTED = "#E8ECF1", "#8C95A4"
RED, CYAN, AMBER, TRAIL = DEFAULT["red"], "#2BD4EE", DEFAULT["gold"], "#8FA0B4"
ICON_R = 0.55

dx, dz = STORE[0] - HOME[0], STORE[1] - HOME[1]
LENGTH = math.hypot(dx, dz)                       # 10 units = 5 km
D = (dx / LENGTH, dz / LENGTH)                    # along the road
N = (-D[1], D[0])                                 # to its left (up-left on screen)
ANGLE = math.degrees(math.atan2(dz, dx))          # 36.87 degrees


def T(frame):
    """A frame of the brief (24 fps) in seconds."""
    return frame / 24


def P(x, z, depth=0.0):
    return (x, depth, z)


def along(p, s, depth=0.0):
    """The point s units along the road from p."""
    return P(p[0] + D[0] * s, p[1] + D[1] * s, depth)


def text(s, size, color=LABEL):
    return Tex(s, height=size, color=color, math=False)


def place(tex, x, z, align="left", depth=-0.45):
    """Put text with its left (or right) edge at x."""
    cx = x + tex.width / 2 if align == "left" else x - tex.width / 2
    return tex.move_to(P(cx, z, depth))


def strip(a, b, width, color, depth):
    """A street: a rounded bar from a to b."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    s = RoundedRect(L + width, width, color, r=width / 2, depth=depth)
    s.move_to(P((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, depth))
    s.rotate(-math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), "Y")
    return s


class VectorMap(Scene):
    def construct(self):
        self.camera.flat(center=(0, 0), width=16)

        # ---------------------------------------------------------------- SCENE 1: the map (0-3 s)
        streets = [strip((-9, z), (9, z), 0.30, STREET, -0.002) for z in (-2.0, 0.6, 3.6)]
        streets += [strip((x, -5), (x, 5), 0.30, STREET, -0.002) for x in (-5.6, -2.2, 1.4, 5.6)]
        streets += [strip((-9, z), (9, z), 0.14, MINOR, -0.001) for z in (-4.3, -0.7, 2.1)]
        streets += [strip((x, -5), (x, 5), 0.14, MINOR, -0.001) for x in (-7.3, -3.9, -0.4, 3.5, 7.3)]
        parks = [RoundedRect(w, h, PARK, r=0.3, depth=-0.004).move_to(P(x, z, -0.004))
                 for x, z, w, h in ((0.2, 3.0, 2.6, 1.3), (6.4, -3.0, 2.0, 1.4), (-6.9, 1.9, 1.6, 2.4))]
        a, b = along(HOME, -0.8), along(STORE, 0.8)
        road = strip((a[0], a[2]), (b[0], b[2]), 0.62, ROAD, -0.008)
        centre = DashedLine(along(HOME, -0.6, -0.012), along(STORE, 0.6, -0.012), color=CENTRE,
                            stroke=0.022, dash=0.26, gap=0.2, glow=1.0)
        self.play(*[FadeIn(m) for m in streets], duration=1.0, lag=0.06, at=0.0)
        self.play(*[FadeIn(m) for m in parks], FadeIn(road), FadeIn(centre), duration=0.8, at=0.9)

        home = icon("home").move_to(P(*HOME, -0.3))
        home_label = place(text("Home", 0.44), HOME[0] - ICON_R - 0.25, HOME[1], align="right")
        self.play(PopIn(home), duration=0.6, at=T(46))
        self.play(FadeIn(home_label, shift=(0.15, 0, 0)), duration=0.5, at=T(56))

        # ---------------------------------------------------------------- SCENE 2: the address (3-10 s)
        store = icon("store").move_to(P(*STORE, -0.3))
        self.play(PopIn(store), duration=0.6, at=T(72))
        pin = Pin(size=0.95, color=RED).move_to(P(STORE[0], STORE[1] + ICON_R + 0.02, -0.35))
        self.play(Drop(pin), duration=0.65, at=T(96))
        self.play(Create(Pulse(P(*STORE, -0.28), ICON_R + 0.1, color=RED)), duration=1.3, at=T(110))
        name = place(text("Grocery store", 0.38), STORE[0] + ICON_R + 0.3, STORE[1] + 0.2)
        fixed = place(text("Fixed location", 0.29, MUTED), STORE[0] + ICON_R + 0.3, STORE[1] - 0.25)
        self.play(FadeIn(name, shift=(-0.15, 0, 0)), FadeIn(fixed, shift=(-0.15, 0, 0)), duration=0.5,
                  lag=0.25, at=T(120))
        # frames 192-240: everything holds still

        # ---------------------------------------------------------------- SCENE 3: the journey (10-16 s)
        self.play(FadeOut(fixed), duration=0.4, at=T(240))
        start, end = along(HOME, ICON_R + 0.55, -0.32), along(STORE, -(ICON_R + 0.6), -0.32)
        auto = car().move_to(start)
        auto.rotate(-ANGLE, "Y")
        trail = Line(along(HOME, ICON_R + 0.55, -0.02), along(STORE, -(ICON_R + 0.6), -0.02), color=TRAIL,
                     stroke=0.05, glow=1.0)
        self.play(FadeIn(auto), duration=0.3, at=T(242))
        self.play(MoveTo(auto, end), Create(trail), duration=4.6, at=T(250))
        self.play(FadeOut(auto), FadeOut(trail), duration=0.5, at=T(372))

        # ---------------------------------------------------------------- SCENE 4: distance (16-19 s)
        arrow = Arrow(along(HOME, ICON_R + 0.18, -0.05), along(STORE, -(ICON_R + 0.3), -0.05), color=CYAN,
                      stroke=0.07, glow=1.0).add_halo(width=3.2, opacity=0.2)
        self.play(Create(arrow), duration=T(36), at=T(384))
        mid = (HOME[0] + dx / 2, HOME[1] + dz / 2)
        distance = Card("Distance", "5 km").move_to(P(mid[0] + N[0] * 2.0, mid[1] + N[1] * 2.0, -0.4))
        self.play(PopIn(distance), duration=0.5, at=T(424))

        # ---------------------------------------------------------------- SCENE 5: direction (19-22 s)
        east_end = (HOME[0] + 4.2, HOME[1])
        east = DashedLine(P(HOME[0] + ICON_R + 0.15, HOME[1], -0.04), P(*east_end, -0.04), color=AMBER,
                          stroke=0.03, dash=0.22, gap=0.14, glow=1.0)
        east_label = place(text("East", 0.36, AMBER), east_end[0] + 0.2, east_end[1])
        self.play(Create(east), duration=0.6, at=T(456))
        self.play(FadeIn(east_label), duration=0.4, at=T(464))
        sweep = Arc(P(*HOME, -0.06), 2.75, start=0, angle=ANGLE, color=AMBER, stroke=0.035, glow=1.0)
        fill = Wedge(P(*HOME), 2.75, 0, ANGLE, AMBER, opacity=0.16, depth=-0.03)
        self.play(Create(sweep), FadeIn(fill), duration=0.75, at=T(468))
        direction = Card("Direction", r"37\textdegree{} north of east")
        direction.move_to(P(mid[0] - N[0] * 2.3 + 1.1, mid[1] - N[1] * 2.3 - 0.1, -0.4))
        self.play(PopIn(direction), duration=0.5, at=T(486))
        self.wait(22 - self.t)                                      # hold until frame 528
