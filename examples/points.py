"""Points, vectors and guide lines: ax.dot, ax.vector, ax.guides.

    animatica points.py -a -s
    animatica points.py Points2D -qm -p
"""
from animatica import *  # noqa: F403


class Points2D(Scene):
    def construct(self):
        ax = Axes(x_range=(-1, 5, 1), y_range=(-1, 4, 1), numbers=True, labels=("x", "y"), grid=True)
        self.camera.frame(ax, margin=0.06)
        self.play(Create(ax), duration=2)
        p = ax.dot(3, 2, label="P(3,\,2)")
        g = ax.guides(3, 2)
        self.play(Create(p), duration=0.8)
        self.play(Create(g), duration=1)
        u = ax.vector(4, 1, label=r"\vec u", direction="r")
        v = ax.vector(1, 3, label=r"\vec v", direction="u")
        self.play(Create(u), Create(v), duration=1.5, lag=0.3)
        self.wait(1)


class Points3D(Scene):
    def construct(self):
        ax = ThreeDAxes(x_range=(0, 4, 1), y_range=(0, 4, 1), z_range=(0, 3, 1), numbers=True,
                        labels=("x", "y", "z"), grid=True, grid_minor=False)
        self.camera.frame(ax, theta=-55, phi=65, margin=0.06)
        self.play(Create(ax), duration=2)
        p = ax.dot(3, 2, 2.5, label="P")
        g = ax.guides(3, 2, 2.5)
        v = ax.vector(3, 2, 2.5)
        self.play(Create(v), duration=1.2)
        self.play(Create(p), Create(g), duration=1)
        self.play(OrbitCamera(40, frame=[ax]), duration=3)
        self.wait(0.5)
