"""Tug: a point is pulled but stays anchored; a vector slides freely and is still the same vector.

    animatica free_vector.py -p
    animatica free_vector.py --at 0.55,3.6,5.6
"""
from animatica import *  # noqa: F403

DEFAULT.update(font="sans", graph_font="libertine", background="#0E1216", bloom=0.6, vignette=1.0,
               floor=False)
CYAN = "#2BD4EE"


class FreeVector(Scene):
    def construct(self):
        self.camera.flat(center=(3.3, 1.6), width=10)
        ax = Axes(x_range=(-0.5, 7.5, 1), y_range=(-0.5, 3.5, 1), numbers=True, grid=True, grid_minor=False)
        p = ax.dot(2, 3, label="(2,\\ 3)", color="red", radius=0.09)
        v = ax.vector(2, 3, color=CYAN)
        self.add(ax, p, v)
        self.wait(0.3)
        self.play(Tug(p, toward=(0.3, 0, 0.2)), duration=1.4)            # anchored: it springs back
        ghost = ax.vector(2, 3, color=CYAN)
        self.add(ghost)
        self.play(FadeTo(ghost, 0.15), MoveTo(v, ax.c2p(3, 0)), duration=1.3)   # slide by (3, 0)
        ghost2 = ax.vector(5, 3, start=(3, 0), color=CYAN)          # end is absolute: (3,0)+(2,3)
        self.add(ghost2)
        self.play(FadeTo(ghost2, 0.15), MoveTo(v, ax.c2p(5, 0.5)), duration=1.3)
        self.play(FadeTo(ghost, 1), FadeTo(ghost2, 1), duration=0.5)
        self.play(Indicate(ghost, scale=1.0), Indicate(ghost2, scale=1.0), Indicate(v, scale=1.0), duration=0.6)
        self.wait(0.5)
