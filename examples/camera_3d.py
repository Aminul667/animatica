"""3D camera: automatic framing, even text size, camera moves.

    animatica camera_3d.py Orbit3D -p        arc moves + re-framing
    animatica camera_3d.py Spin3D -p         slow ambient spin under the other animations
    animatica camera_3d.py Combine3D -p      a camera move during the spin: the two combine
"""
from animatica import *  # noqa: F403


def make_axes():
    return ThreeDAxes(x_range=(0, 4, 1), y_range=(0, 4, 1), z_range=(0, 3, 1), numbers=True,
                      labels=("x", "y", "z"), grid=True, grid_minor=False)


class Orbit3D(Scene):
    def construct(self):
        ax = make_axes()
        self.camera.frame(ax, theta=-60, phi=65)               # aim + zoom to fit, no guessing
        self.play(Create(ax), duration=2.5)
        self.play(OrbitCamera(90, frame=[ax]), duration=4)     # quarter turn, re-fitting as it goes
        self.play(MoveCamera(phi=40, frame=[ax]), duration=2)  # look from higher, re-fit
        self.wait(1)


class Spin3D(Scene):
    def construct(self):
        ax = make_axes()
        self.camera.frame(ax, theta=-60, phi=65, margin=0.12)
        self.play(OrbitCamera(60, ease="linear"), duration=6, background=True)   # runs underneath
        self.play(Create(ax), duration=2.5)
        self.wait(3.5)


class Combine3D(Scene):
    def construct(self):
        ax = make_axes()
        self.camera.frame(ax, theta=-60, phi=65, margin=0.12)
        self.play(OrbitCamera(80, ease="linear"), duration=8, background=True)   # spins the whole time
        self.play(Create(ax), duration=2.5)
        self.play(MoveCamera(phi=45), duration=3)          # rises while still spinning
        self.wait(2.5)
