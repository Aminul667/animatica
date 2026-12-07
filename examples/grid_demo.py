"""Grids and axis colours. Two scenes in one file:

    animatica grid_demo.py GridPlane -s       last frame of the 2D scene
    animatica grid_demo.py GridSpace -p       3D scene video, opened when done
    animatica grid_demo.py -a                 both
"""
from animatica import *  # noqa: F403


class GridPlane(Scene):
    """2D: major + minor grid inside the ranges."""

    def construct(self):
        self.camera.flat(center=(1.5, 1.2), width=10.5)
        ax = Axes(x_range=(-2, 5, 1), y_range=(-1, 3, 1), numbers=True, labels=("x", "y"),
                  grid=True, grid_divisions=4)
        self.play(Create(ax), duration=2.5)
        self.wait(1)


class GridSpace(Scene):
    """3D: major lines only on the floor."""

    def construct(self):
        ax = ThreeDAxes(x_range=(0, 4, 1), y_range=(0, 4, 1), z_range=(0, 3, 1), numbers=True,
                        labels=("x", "y", "z"), grid=True, grid_minor=False)
        self.camera.frame(ax, theta=-60, phi=62)
        self.play(Create(ax), duration=2.5)
        self.wait(1)
