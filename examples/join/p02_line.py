"""Join example, part 2: A line through the dots. Opens on part 1's last frame; silent.

    animatica join p*.py -ql -p
"""
from animatica import *  # noqa: F403
import p01_dots


class Line_(Scene):
    def construct(self):
        self.camera.flat(center=(0, 0), width=8)
        dots = p01_dots.last_frame(self)
        self.play(Create(Line(dots[0], dots[2])), duration=1.2, at=0.3)
        self.wait(0.8)
