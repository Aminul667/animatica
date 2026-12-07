"""Graphs: ax.plot and ax.plot_parametric.

    animatica plots.py -a -s           last frames
    animatica plots.py Plot2D -qm -p   the video
"""
import math

from animatica import *  # noqa: F403


class Plot2D(Scene):
    """Two curves trace in; tan x breaks at its asymptotes instead of drawing vertical lines."""

    def construct(self):
        ax = Axes(x_range=(-6, 6, 1), y_range=(-3, 3, 1), numbers=True, labels=("x", "y"), grid=True)
        self.camera.frame(ax, margin=0.05)
        self.play(Create(ax), duration=2)
        sin = ax.plot(math.sin)
        par = ax.plot(lambda x: x * x / 4 - 2)
        tan = ax.plot(math.tan)
        self.play(Create(sin), duration=2)
        self.play(Create(par), duration=2)
        self.play(Create(tan), duration=2.5)
        self.wait(1)


class Plot3D(Scene):
    """A helix around the z axis, and a wave standing in the x-z plane."""

    def construct(self):
        ax = ThreeDAxes(x_range=(-3, 3, 1), y_range=(-3, 3, 1), z_range=(0, 4, 1), numbers=True,
                        labels=("x", "y", "z"), grid=True, grid_minor=False)
        self.camera.frame(ax, theta=-55, phi=65, margin=0.06)
        helix = ax.plot_parametric(lambda t: (2 * math.cos(t), 2 * math.sin(t), t / 5), t_range=(0, 6 * math.pi))
        wave = ax.plot(lambda x: 2 + math.sin(2 * x))
        self.play(Create(ax), duration=2)
        self.play(Create(helix), duration=3)
        self.play(Create(wave), duration=2)
        self.wait(1)
