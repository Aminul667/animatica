"""A walk and its displacement: a person walks a winding Path from a mailbox (Walk draws the trail in
step); a LiveArrow tracks the change in position, with a live [x y] readout (Coords column=True);
walking back shrinks it to zero.

    animatica walk.py -p
    animatica walk.py --at 2,4.5,8
"""
from animatica import *  # noqa: F403
from animatica.axes import Grid

DEFAULT.update(font="sans", graph_font="libertine", background="#0E1216", bloom=0.6, vignette=1.0, floor=False)
CYAN, TRAIL = "#2BD4EE", "#8FA0B4"


def P(x, z, depth=0.0):
    return (x, depth, z)


class WalkDemo(Scene):
    def construct(self):
        self.camera.flat(center=(0, 0), width=12)
        self.add(Grid(Axes(x_range=(-8, 8, 1), y_range=(-5, 5, 1), ticks=False, tips=False), minor=False,
                      at_axes=True))
        home = (-4, -1)
        box = icon("mailbox", radius=0.4).move_to(P(*home, -0.3))
        walker = person(size=0.6).move_to(P(*home, -0.34))
        out = Path([P(*home, -0.02), P(-2.5, 1.5, -0.02), P(0, 0, -0.02), P(1.5, 2.5, -0.02), P(3.5, 1, -0.02)],
                   color=TRAIL, stroke=0.025, glow=1.0)
        back = Path([P(3.5, 1, -0.02), P(2, -2, -0.02), P(-1, -2.5, -0.02), P(*home, -0.02)],
                    color=TRAIL, stroke=0.025, glow=1.0)
        d = LiveArrow(color=CYAN)
        readout = Coords(0, 0, decimals=1, height=0.34, color=CYAN, column=True, signed=True,
                         theme=DEFAULT.graph)
        self.play(PopIn(box), PopIn(walker), duration=0.5)
        self.play(Walk(walker, out, bob=0.03), Track(d, P(*home, -0.05), walker, readout=readout), duration=4)
        self.play(FadeIn(readout), duration=0.5, at=1.2)   # keyed after Track, still shows the live count
        self.play(FadeTo(out, 0.35), duration=0.5)
        self.play(Walk(walker, back, bob=0.03), Track(d, P(*home, -0.05), walker, readout=readout), duration=3)
        self.wait(0.6)
