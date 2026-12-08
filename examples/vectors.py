"""Vectors: components, and adding head to tail.

    animatica vectors.py -p
"""
from animatica import *  # noqa: F403


class AddVectors(Scene):
    def construct(self):
        ax = Axes(x_range=(-1, 6, 1), y_range=(-1, 5, 1), x_length=7, y_length=6, numbers=True,
                  labels=("x", "y"), grid=True)
        self.camera.frame(ax, margin=0.06)
        self.play(Create(ax), duration=1.5)

        u = ax.vector(4, 1, label=r"\vec u", direction="ur")
        v = ax.vector(1, 3, label=r"\vec v", direction="r")
        self.play(Create(u), Create(v), duration=1.2, lag=0.3)

        parts = u.components(labels=("4", "1"))           # its parts along x, then y
        self.play(Create(parts), duration=1.0)
        self.wait(0.5)
        self.play(FadeOut(parts), duration=0.4)

        self.play(HeadToTail(v, u), duration=1.2)          # v slides to start at u's tip
        w = u.plus(v, label=r"\vec u + \vec v", direction="ul")
        self.play(Create(w), duration=1.2)
        self.wait(1)
