"""Surfaces: ax.surface.

    animatica surfaces.py -a -s
    animatica surfaces.py Wave -qm -p
"""
import math

from animatica import *  # noqa: F403


class Wave(Scene):
    """A ripple rising out of the floor, then the camera turns around it."""

    def construct(self):
        ax = ThreeDAxes(x_range=(-3, 3, 1), y_range=(-3, 3, 1), z_range=(0, 3, 1), numbers=True,
                        labels=("x", "y", "z"), grid=True, grid_minor=False)
        self.camera.frame(ax, theta=-55, phi=62, margin=0.06)
        s = ax.surface(lambda x, y: 1.4 + math.cos(math.hypot(x, y) * 1.8) * math.exp(-0.15 * (x * x + y * y)))
        self.play(Create(ax), duration=2)
        self.play(Create(s), duration=3)
        self.play(OrbitCamera(60, frame=[ax]), duration=4)
        self.wait(0.5)


class Saddle(Scene):
    """z = (x^2 - y^2) / 4 + 1.5, in another colour, with a point on it."""

    def construct(self):
        ax = ThreeDAxes(x_range=(-2, 2, 1), y_range=(-2, 2, 1), z_range=(0, 3, 1), numbers=True,
                        labels=("x", "y", "z"), grid=True, grid_minor=False)
        self.camera.frame(ax, theta=-40, phi=60, margin=0.06)
        f = lambda x, y: (x * x - y * y) / 4 + 1.5   # noqa: E731
        s = ax.surface(f, resolution=(40, 40), wire_every=5)
        p = ax.dot(1, -1, f(1, -1), label="P")
        self.play(Create(ax), duration=1.5)
        self.play(Create(s), duration=2.5)
        self.play(Create(p), duration=0.8)
        self.wait(1)
