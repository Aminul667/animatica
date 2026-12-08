"""A project layout: one folder per chapter, shared code at the project root.

    project/
      animatica.toml        marks the root; the runner adds this folder to Python's path
      common/look.py        the shared look
      chapter01/intro.py    this scene: `from common.look import *` works from here

    animatica intro.py --at 1.5        (run from chapter01/, as usual)
"""
from animatica import *  # noqa: F403
from common.look import ACCENT

class Intro(Scene):
    def construct(self):
        self.camera.flat(center=(0, 0), width=10)
        title = Tex("Chapter 1", height=0.8, math=False)
        self.play(FadeIn(title), duration=0.8)
        self.play(Create(Arrow((-2, 0, -1.2), (2, 0, -1.2), color=ACCENT)), duration=0.8)
        self.wait(0.5)
