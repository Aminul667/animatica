"""Test animation for the axes: title, axes drawn in, a labelled point placed with c2p(),
mixing sequential timing and timestamps.

  Build only (open media/AxesTest.blend in Blender and press Space to play):
      animatica axes_test.py --blend
  Render when wanted:
      animatica axes_test.py --at 1,3,5
      animatica axes_test.py -p
"""

from animatica import *  # noqa: F403
from mathutils import Vector


class AxesTest(Scene):
    def construct(self):
        self.camera.flat(center=(2, 1.45), width=10.5)

        # 0.0 s - title slides in
        title = Tex(r"\text{The coordinate plane}", height=0.45).move_to((2, 0, 3.95))
        self.play(FadeIn(title, shift=(0, 0, -0.3)), duration=0.8)

        # 0.8 s - axes are drawn
        ax = Axes(x_range=(-1, 5, 1), y_range=(-1, 3, 1), numbers=True, labels=("x", "y"))
        self.play(Create(ax), duration=2)
        self.mark("axes drawn")

        # 4.0 s (timestamp) - a point and its label, placed with maths coordinates
        point = Tex(r"\bullet", height=0.16, color=DEFAULT.color(1)).move_to(ax.c2p(3, 2))
        label = Tex(r"(3,\,2)", height=0.32, color=DEFAULT.color(1)).move_to(ax.c2p(3, 2) + Vector((0.55, 0, 0.3)))
        self.play(FadeIn(point), FadeIn(label, shift=(0, 0, 0.2)), at=4.0, duration=0.6)
        self.mark("point shown")

        # hold, then everything fades out together
        self.wait(1.5)
        self.play(FadeOut(title), FadeOut(ax), FadeOut(point), FadeOut(label), duration=0.8)
        self.wait(0.3)


