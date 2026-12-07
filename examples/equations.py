"""Equations: Write and Transform.

    animatica equations.py -qm -p
"""
from animatica import *  # noqa: F403


class Expand(Scene):
    def construct(self):
        self.camera.flat(center=(0, 0.3), width=9)
        eq1 = Tex(r"(a+b)^2", height=0.7).move_to((0, 0, 1.2))
        self.play(Write(eq1), duration=1.5)
        self.wait(0.5)
        eq2 = Tex(r"a^2 + 2ab + b^2", height=0.7).move_to((0, 0, 1.2))
        self.play(Transform(eq1, eq2), duration=1.6)
        self.wait(0.5)
        eq3 = Tex(r"a + b = b + a", height=0.7).move_to((0, 0, -0.4))
        self.play(Write(eq3), duration=1.5)
        eq4 = Tex(r"b + a = a + b", height=0.7).move_to((0, 0, -0.4))
        self.play(Transform(eq3, eq4), duration=1.6)
        self.wait(1)
