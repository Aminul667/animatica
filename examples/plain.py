"""The house look without the glow: plain white lines, no halo, no darkened corners.

    animatica plain.py Plain2D -p
    animatica plain.py Plain3D -p
"""
import math

from animatica import *  # noqa: F403

# switch the glow off for everything in this file
DEFAULT.look = "flat"      # lines and text are exactly their colour (no over-bright glow)
DEFAULT.bloom = 0          # no halo
DEFAULT.vignette = 1       # no darkened corners (1 = off)
DEFAULT.grid = "#3A3A3E"   # without glow dimming them, grid lines need a darker colour
DEFAULT.grid_minor = "#1E1E21"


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
                        labels=("x", "y", "z"), grid=True, grid_minor=False, floor=False)
        self.camera.frame(ax, theta=-60, phi=65)
        self.play(Create(ax), duration=2)
        h = ax.plot_parametric(lambda t: (2 + 1.5 * math.cos(t), 2 + 1.5 * math.sin(t), t / 4),
                               t_range=(0, 11))
        self.play(Create(h), duration=2.5)
        self.play(OrbitCamera(40, frame=[ax]), duration=3)
        self.wait(0.5)
