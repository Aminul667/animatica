r"""A scene with its own pixel size: Scene.resolution. Here a square 800 × 800 picture, e.g. a
profile picture or a logo; the quality (-q) then sets only the frame rate and samples, and the
output is named by its pixels (media/Square/Square_800x800.mp4).

    animatica square.py --last-frame
"""
from animatica import *  # noqa: F403


class Square(Scene):
    resolution = (800, 800)

    def construct(self):
        self.camera.flat(center=(0, 0), width=6)
        ax = Axes(x_range=(-2, 2, 1), y_range=(-2, 2, 1), x_length=4, y_length=4, ticks=False)
        curve = ax.plot(lambda x: x**3 - 3 * x, stroke=0.06)
        self.play(Create(ax), duration=0.6)
        self.play(Create(curve), duration=1.2)
        self.wait(0.5)
