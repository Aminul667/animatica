"""A number line with a point, and a reading that counts along with it.

    animatica counting.py -p
    animatica counting.py --at 3.75,5.2,6.5,8      (stills)
"""
from animatica import *  # noqa: F403


class Counting(Scene):
    def construct(self):
        self.camera.flat(center=(0, 0.2), width=10)
        line = NumberLine((0, 4, 1), length=8, number_size=0.32).move_to((-4, 0, -0.9))
        self.play(Create(line), duration=1.5)
        d = line.dot(0)
        self.play(Create(d), duration=0.5)

        label = Tex(r"x =", height=0.8).move_to((-0.9, 0, 1.2))
        x = Number(0, decimals=2, height=0.8).next_to(label)
        self.play(FadeIn(label), FadeIn(x), duration=0.5)

        self.play(MoveTo(d, line.n2p(3.5)), Count(x, 3.5), duration=2.5)    # the reading follows the point
        self.wait(0.5)
        self.play(MoveTo(d, line.n2p(1 / 3)), Count(x, 1 / 3), duration=2)
        self.wait(1)
