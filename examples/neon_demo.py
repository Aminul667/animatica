"""Neon look in motion (styling from look_compare.py, not yet in the package).

    animatica neon_demo.py -a -qm -p
"""
from animatica import *  # noqa: F403
from look_compare import NEON, _compositor, _glow, dress_neon, dress_neon_3d


class NeonDemo3D(Scene):
    def __init__(self):
        super().__init__(theme=NEON)

    def construct(self):
        ax = ThreeDAxes(x_range=(-5, 5, 1), y_range=(-4, 5, 1), z_range=(0, 5, 1), numbers=True,
                        labels=("x", "y", "z"), grid=True, grid_minor=False, theme=NEON, number_size=0.17, label_size=0.32)
        dress_neon_3d(self, ax)
        self.camera.frame(ax, theta=-62, phi=66, margin=0.06)
        # one camera move over the whole shot: drift round and a little higher, re-fitting at the end
        self.play(OrbitCamera(28, phi=56, frame=[ax]), duration=9, background=True)
        self.play(Create(ax), duration=3)
        self.wait(6)


class NeonDemo2D(Scene):
    def __init__(self):
        super().__init__(theme=NEON)

    def construct(self):
        self.camera.flat(center=(1.6, 1.25), width=10.5)
        ax = Axes(x_range=(-2, 5, 1), y_range=(-1, 3, 1), numbers=True, labels=("x", "y"), grid=True, theme=NEON)
        dress_neon(self, ax)
        eq = Tex(r"f(x) = \sin x + \tfrac{1}{2}x^2", height=0.42, theme=NEON).move_to((2.9, 0, 2.55))
        for m in eq.mats:
            _glow(m, 1.15)
        _compositor(self)
        self.play(Create(ax), duration=2.5)
        self.play(FadeIn(eq, shift=(0, 0, -0.3)), duration=1)
        self.wait(1.5)
        self.play(FadeOut(eq), duration=0.8)
        self.wait(0.5)
