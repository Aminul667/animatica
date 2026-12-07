"""Pointing at terms of an equation: Box, Underline, Note and Indicate.

    animatica highlights.py -p
    animatica highlights.py --at 2.4,4.6,7,9.2      (stills)
"""
from animatica import *  # noqa: F403


class Highlights(Scene):
    def construct(self):
        self.camera.flat(center=(0, 0), width=9)
        eq = Tex(r"\int_0^1 x^2\,dx = ?", height=0.9).move_to((0, 0, 0.3))
        self.play(Write(eq), duration=1.5)

        box = Box(eq.part("?"))                       # a box draws itself around the question mark
        self.play(Create(box), duration=0.9)

        line = Underline(eq.part("x^2"))              # the integrand, underlined left to right
        self.play(Create(line), duration=0.7)
        note = Note(eq.part("x^2"), "the height of each strip", direction="d", distance=0.8)
        self.play(Create(note), duration=1.2)
        self.wait(0.6)

        self.play(FadeOut(line), FadeOut(note), duration=0.5)
        self.play(Indicate(eq.part("?")), duration=1.0)    # the question mark swells and flashes
        self.play(Indicate(eq.part("1")), Indicate(eq.part("0")), duration=1.0)   # the limits
        self.wait(1)
