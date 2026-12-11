"""Join example, part 1: Three dots, one per click. Its sound is the clicks of examples/voice.py.

    animatica join p*.py -ql -p          render both parts (if needed) and join them
"""
import os
import sys

from animatica import *  # noqa: F403

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from voice import CLICKS, WAV  # noqa: E402  (makes the clicks file if it is missing)


class Dots(Scene):
    voice = WAV

    def construct(self):
        self.camera.flat(center=(0, 0), width=8)
        dots = [Dot((x, 0, 0), radius=0.25) for x in (-2, 0, 2)]
        for d, t in zip(dots, CLICKS):
            self.play(Create(d), duration=0.25, at=t)
        self.wait(0.3)

    @staticmethod
    def positions():
        return [(-2, 0, 0), (0, 0, 0), (2, 0, 0)]


def last_frame(scene):
    dots = [Dot(p, radius=0.25) for p in Dots.positions()]
    scene.add(*dots, at=0)
    return dots
