"""Smooth fades: every fade (FadeIn, FadeOut, FadeTo, a Create that fades) blends see-through
materials properly, so a grid or axes passing through half opacity look clean, not grainy.

    animatica smooth_fade.py --at 0.5,2.2        (mid fade in, mid fade out)
"""
from animatica import *  # noqa: F403
from animatica.axes import Grid

DEFAULT.update(font="sans", graph_font="libertine", background="#0E1216", bloom=0.6, vignette=1.0, floor=False)


class SmoothFade(Scene):
    def construct(self):
        self.camera.flat(center=(0, 0), width=12)
        grid = Grid(Axes(x_range=(-7, 7, 1), y_range=(-4, 4, 1), ticks=False, tips=False), minor=False,
                    at_axes=True)
        ax = Axes(x_range=(-5, 5, 1), y_range=(-3, 3, 1), numbers=True)
        self.play(FadeIn(grid), FadeIn(ax), duration=1.0)
        self.wait(0.7)
        self.play(FadeOut(grid), FadeOut(ax), duration=1.0)
