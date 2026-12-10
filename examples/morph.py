"""A graph that changes shape: ax.plot(f, morph=True) and MorphTo.

    animatica morph.py -s                  last frame
    animatica morph.py --at 1.5,3.5,5      mid-morph stills
    animatica morph.py Morph -qm -p        the video
"""
from animatica import *  # noqa: F403


def cubic(a, b, c, d):
    return lambda x: a * x**3 + b * x**2 + c * x + d


class Morph(Scene):
    """y = x³ - 3x becomes -x³ + 2x + 1 and back, with a live reading of a: the ends leave the
    window and are cut off at its edge, and every frame is the exact in-between cubic."""

    def construct(self):
        ax = Axes(x_range=(-4, 4, 1), y_range=(-6, 6, 2), x_length=8, y_length=6, numbers=True,
                  labels=("x", "y"))
        self.camera.frame(ax, margin=0.12)
        g = ax.plot(cubic(1, 0, -3, 0), morph=True)
        label = Tex(r"a =", height=0.45).move_to(ax.c2p(-3.2, 5.2))
        a = Number(1, decimals=1, height=0.45).next_to(label)
        self.play(Create(ax), duration=1.2)
        self.play(Create(g), FadeIn(label), FadeIn(a), duration=1.2)
        self.play(MorphTo(g, cubic(-1, 0, 2, 1)), Count(a, -1), duration=2)
        self.wait(0.5)
        self.play(MorphTo(g, cubic(1, 0, -3, 0)), Count(a, 1), duration=2)
        self.wait(0.5)
