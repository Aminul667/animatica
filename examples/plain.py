"""The default look: plain white lines on near-black, Desmos colours for curves and points.

    animatica plain.py Plain2D -p
    animatica plain.py Plain3D -p
"""
import math

from animatica import *  # noqa: F403

class Plain2D(Scene):
    def construct(self):
        self.camera.flat(center=(2, 1.5), width=11)
        ax = Axes(x_range=(-1, 5, 1), y_range=(-1, 3, 1), numbers=True, labels=("x", "y"), grid=True)
        self.play(Create(ax), duration=2)
        g = ax.plot(lambda x: 0.5 + 2 * math.sin(x) * math.exp(-x / 4))
        self.play(Create(g), duration=2)
        p = ax.dot(2, 2, label="P")
        self.play(Create(p), duration=0.6)
        eq = Tex(r"y = \tfrac12 + 2\sin x\, e^{-x/4}", height=0.45).move_to((2.4, 0, 4.0))
        self.play(Write(eq), duration=1.5)
        self.wait(1)


class Plain3D(Scene):
    def construct(self):
        ax = ThreeDAxes(x_range=(0, 4, 1), y_range=(0, 4, 1), z_range=(0, 3, 1), numbers=True,
                        labels=("x", "y", "z"), grid=True, grid_minor=False)
        self.camera.frame(ax, theta=-60, phi=65)
        self.play(Create(ax), duration=2)
        h = ax.plot_parametric(lambda t: (2 + 1.5 * math.cos(t), 2 + 1.5 * math.sin(t), t / 4),
                               t_range=(0, 11))
        self.play(Create(h), duration=2.5)
        self.play(OrbitCamera(40, frame=[ax]), duration=3)
        self.wait(0.5)
