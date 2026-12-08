"""FadeTo: dim one thing to point at another, then bring it back (same numbers, two meanings).

    animatica fade_to.py -p
    animatica fade_to.py --at 2.5,4.2,5.8
"""
from animatica import *  # noqa: F403

DEFAULT.update(font="sans", background="#0E1216", bloom=0.6, vignette=1.0, floor=False)


class FadeToDemo(Scene):
    def construct(self):
        self.camera.flat(center=(1.8, 1.6), width=9)
        ax = Axes(x_range=(-0.5, 4.5, 1), y_range=(-0.5, 3.5, 1), numbers=True, grid=True, grid_minor=False)
        v = ax.vector(3, 2, color="#2BD4EE")
        p = ax.dot(3, 2, label="(3,\\ 2)", color="red", radius=0.09)
        self.play(Create(ax), duration=1.0)
        self.play(Create(p), duration=0.5)
        self.play(Create(v), duration=0.8)
        self.wait(0.4)
        self.play(FadeTo(v, 0.2), duration=0.5)                 # the point alone: a location
        self.wait(0.8)
        self.play(FadeTo(v, 1), FadeTo(p, 0.3), duration=0.5)   # the arrow: a path from the origin
        self.wait(0.8)
        self.play(FadeTo(p, 1), duration=0.5)
        self.wait(0.6)
