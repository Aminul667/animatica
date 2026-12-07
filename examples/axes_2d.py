"""Visual test: 2D axes with numbers and labels, drawn in."""

from animatica import *  # noqa: F403


class Axes2D(Scene):
    def construct(self):
        self.camera.flat(center=(2, 1.1), width=10)
        ax = Axes(x_range=(-1, 5, 1), y_range=(-1, 3, 1), numbers=True, labels=("x", "y"))
        self.play(Create(ax), duration=2)
        self.mark("axes drawn")
        self.wait(1)


