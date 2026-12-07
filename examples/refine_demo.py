"""Riemann rectangles splitting: 2 -> 4 -> 10 (a short test of Refine).

    animatica refine_demo.py -p
"""
from animatica import *  # noqa: F403


def f(x):
    return x * x


class RefineDemo(Scene):
    def construct(self):
        self.camera.flat()
        ax = Axes(x_range=(0, 1.2, 0.5), y_range=(0, 1.2, 0.5), x_length=6, y_length=6,
                  numbers=True, number_format="{:.1f}", grid=True, grid_minor=False)
        ax.move_to((-3, 0, -3))
        self.camera.frame(ax, margin=0.06)          # fit the view to the axes
        self.add(ax)
        curve = ax.plot(f)
        self.add(curve)
        r = ax.riemann(f, 0, 1, n=2, color=DEFAULT["orange"])
        self.play(Create(r), duration=1.2)
        self.wait(0.5)
        for n in (4, 10):
            finer = ax.riemann(f, 0, 1, n=n, color=DEFAULT["orange"])
            self.play(Refine(r, finer), duration=2.0)
            r = finer
            self.wait(0.6)
