"""Two pushes, one movement: a crate (crate()) seen from above, two workers (icon("worker")) pushing
it right and up-left at once, and the crate sliding off along the sum of the two pushes. A Group
carries the crate, the workers and the force arrows together.

    animatica push_crate.py -p
    animatica push_crate.py --at 1.2,2.4,4.6
"""
import math

from animatica import *  # noqa: F403
from animatica.shapes import Group

DEFAULT.update(font="sans", background="#0E1216", bloom=0.0, vignette=1.0, floor=False)
CYAN, AMBER, GREEN = "#2BD4EE", "#F2B544", "#5BD68A"


def P(x, z, depth=0.0):
    return (x, depth, z)


def push(c, v, color):
    """A force arrow from c along v."""
    return Arrow(P(*c, -0.4), P(c[0] + v[0], c[1] + v[1], -0.4), color=color, stroke=0.06,
                 glow=1.0).add_halo(width=3.0, opacity=0.2)


class PushCrate(Scene):
    def construct(self):
        self.camera.flat(center=(0, 0), width=12)
        c, f1, f2 = (-2.2, -1.6), (2.6, 0.0), (-0.9, 1.8)            # the crate, the two pushes
        box = crate(1.1).move_to(P(*c, -0.3))
        u2 = (f2[0] / math.hypot(*f2), f2[1] / math.hypot(*f2))
        w1 = icon("worker", radius=0.36).move_to(P(c[0] - 1.05, c[1], -0.32))                    # behind each push
        w2 = icon("worker", radius=0.36).move_to(P(c[0] - u2[0] * 1.05, c[1] - u2[1] * 1.05, -0.32))
        a1, a2 = push(c, f1, CYAN), push(c, f2, AMBER)
        self.play(PopIn(box), duration=0.5)
        self.play(PopIn(w1), PopIn(w2), duration=0.5, at=0.4)
        self.play(Tug(w1, toward=(0.15, 0, 0), pulls=1), Create(a1), duration=0.7, at=1.0)
        self.play(Tug(w2, toward=(u2[0] * 0.15, 0, u2[1] * 0.15), pulls=1), Create(a2), duration=0.7, at=1.6)
        moving = Group(box, w1, w2, a1, a2)
        net = (f1[0] + f2[0], f1[1] + f2[1])
        self.play(MoveTo(moving, (net[0], 0, net[1])), duration=2.0, at=2.5)
        self.play(FadeOut(w1), FadeOut(w2), FadeTo(a1, 0.25), FadeTo(a2, 0.25), duration=0.5, at=4.6)
        self.play(Create(push(c, net, GREEN)), duration=0.8, at=4.8)
        self.wait(0.6)
