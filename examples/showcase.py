"""The glowing look (the GLOW preset): lines brighter than white with a halo, glossy floor in 3D.

    animatica showcase.py -a -qm -p
"""
from animatica import *  # noqa: F403

DEFAULT.update(**GLOW)      # switch the whole file to the glowing look


class Showcase3D(Scene):
    def construct(self):
        ax = ThreeDAxes(x_range=(-5, 5, 1), y_range=(-4, 5, 1), z_range=(0, 5, 1), numbers=True,
                        labels=("x", "y", "z"), grid=True, grid_minor=False)
        self.camera.frame(ax, theta=-62, phi=66, margin=0.06)
        # one camera move over the whole shot: drift round and a little higher, re-fitting at the end
        self.play(OrbitCamera(28, phi=56, frame=[ax]), duration=9, background=True)
        self.play(Create(ax), duration=3)
        self.wait(6)


class Showcase2D(Scene):
    def construct(self):
        self.camera.flat(center=(1.6, 1.25), width=10.5)
        ax = Axes(x_range=(-2, 5, 1), y_range=(-1, 3, 1), numbers=True, labels=("x", "y"), grid=True)
        eq = Tex(r"f(x) = \sin x + \tfrac{1}{2}x^2", height=0.42).move_to((2.9, 0, 2.55))
        self.play(Create(ax), duration=2.5)
        self.play(FadeIn(eq, shift=(0, 0, -0.3)), duration=1)
        self.wait(1.5)
        self.play(FadeOut(eq), duration=0.8)
        self.wait(0.5)
