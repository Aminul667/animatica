"""Visual test: 3D axes; labels and numbers keep facing the camera."""

from animatica import *  # noqa: F403


class Axes3D(Scene):
    def construct(self):
        self.camera.orbit(theta=-60, phi=65, distance=15, target=(1.6, 1.6, 1.1))
        ax = ThreeDAxes(x_range=(0, 4, 1), y_range=(0, 4, 1), z_range=(0, 3, 1),
                        numbers=True, labels=("x", "y", "z"), camera=self.camera.obj)
        self.play(Create(ax), duration=2.5)
        self.wait(1)


