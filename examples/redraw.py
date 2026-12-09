"""Re-drawing: Create on a vector that is already drawn (or dimmed, or faded out) draws it again
from its start, and it stays whole until that moment; it does not shrink over the gap.

    animatica redraw.py --at 2.5,3.6,5.5        (still whole, re-drawing, a faded one re-drawn)
"""
from animatica import *  # noqa: F403

DEFAULT.update(font="sans", graph_font="libertine", background="#0E1216", bloom=0.6, vignette=1.0, floor=False)


class Redraw(Scene):
    def construct(self):
        self.camera.flat(center=(0, 0), width=12)
        ax = Axes(x_range=(-5, 5, 1), y_range=(-3, 3, 1))
        a = ax.vector(3, 1, color="#2BD4EE")
        b = ax.vector(-2, 2, color="#F2B544")
        self.play(Create(ax), duration=0.8)
        self.play(Create(a), Create(b), duration=1.0)
        self.play(FadeOut(b), duration=0.5, at=2.0)
        self.play(Create(a), duration=1.0, at=3.2)     # drawn: grows again from its tail
        self.play(Create(b), duration=1.0, at=4.6)     # faded out: comes back as it draws
        self.wait(1.0)
