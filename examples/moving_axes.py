"""Moving the origin: the grid is the space and stays; the axes slide over it; a point keeps its place while
its coordinates count. Grid(at_axes=True) draws the lines under the axes too, so no gap shows where
the axes were or past their ends.

    animatica moving_axes.py -p
    animatica moving_axes.py --at 0.5,2.5,4
"""
from animatica import *  # noqa: F403
from animatica.axes import Grid
from animatica.shapes import Dot

DEFAULT.update(font="sans", graph_font="libertine", background="#0E1216", bloom=0.6, vignette=1.0, floor=False)


class MovingAxes(Scene):
    def construct(self):
        self.camera.flat(center=(0, 0), width=12)
        space = Axes(x_range=(-7, 7, 1), y_range=(-4, 4, 1), ticks=False, tips=False)   # only its grid shows
        grid = Grid(space, minor=False, at_axes=True)
        ax = Axes(x_range=(-4.5, 4.5, 1), y_range=(-2.5, 2.5, 1), numbers=True).move_to((-2, 0, -1))
        p = Dot((1, -0.04, 1), radius=0.09, color="red")               # in the space, not on the axes
        c = Coords(3, 2, decimals=1, height=0.42, color="red", theme=DEFAULT.graph).move_to((1.9, -0.04, 1.35))
        self.add(grid, ax, p, c)
        self.wait(0.6)
        self.play(MoveTo(ax, (0, 0, 0)), *c.count(1, 1), duration=2.5)  # origin moves 2 right, 1 up
        self.wait(0.8)
