"""The 2D tools in 3D: vectors, components, head to tail, a 3x3 matrix; lines between points,
angles, arcs and a curved arrow.

    animatica space_3d.py Vectors3D -p
    animatica space_3d.py Geometry3D -p
"""
from animatica import *  # noqa: F403


class Vectors3D(Scene):
    def construct(self):
        ax = ThreeDAxes(x_range=(-3, 4, 1), y_range=(-1, 4, 1), z_range=(0, 3, 1), numbers=True,
                        labels=("x", "y", "z"), grid=True, grid_minor=False)
        self.camera.frame(ax, theta=-50, phi=62, margin=0.04)
        self.play(Create(ax), duration=2)

        u = ax.vector(3, 1, 0, label=r"\vec u")
        v = ax.vector(0, 1, 2, label=r"\vec v")
        self.play(Create(u), Create(v), duration=1.2, lag=0.3)

        parts = v.components(labels=("1", "2"))             # along y, then up z
        self.play(Create(parts), duration=1.0)
        self.wait(0.4)
        self.play(FadeOut(parts), duration=0.4)

        self.play(HeadToTail(v, u), duration=1.2)
        s = u.plus(v, label=r"\vec u + \vec v")
        self.play(Create(s), duration=1.2)
        self.play(OrbitCamera(35, frame=[ax]), duration=2.5)

        quarter_turn = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]     # a quarter turn about the z axis
        self.play(ApplyMatrix(quarter_turn, u, v, s), duration=2.5)
        self.wait(1)


class Geometry3D(Scene):
    def construct(self):
        ax = ThreeDAxes(x_range=(0, 4, 1), y_range=(0, 4, 1), z_range=(0, 3, 1),
                        labels=("x", "y", "z"), grid=True, grid_minor=False)
        self.camera.frame(ax, theta=-62, phi=66, margin=0.08)
        self.play(Create(ax), duration=1.5)

        A = ax.dot(3, 0, 0, label="A", color=DEFAULT.text)
        B = ax.dot(0, 3, 0, label="B", color=DEFAULT.text)
        C = ax.dot(0, 0, 2.5, label="C", color=DEFAULT.text)
        self.play(Create(A), Create(B), Create(C), duration=0.8, lag=0.15)
        sides = [Line(A, B), Line(B, C), Line(C, A)]          # ends stay on the dots
        for side in sides:
            self.play(Create(side), duration=0.5)

        theta = Angle(B, A, C, radius=0.6, label=r"\theta", label_size=0.4, camera=self.camera)
        floor_arc = Arc(ax.c2p(0, 0, 0), 2.0, start=0, angle=90, normal=(0, 0, 1), tips="end",
                        color=DEFAULT["purple"])               # on the floor, from x round to y
        bent = Arrow(C, A, bend=45, color=DEFAULT["gold"])    # curved, in the x-z wall
        self.play(Create(theta), Create(floor_arc), Create(bent), duration=1.2)
        self.play(OrbitCamera(25, frame=[ax]), duration=2.5)

        self.play(FadeOut(theta), FadeOut(bent), duration=0.4)
        self.play(MoveTo(C, ax.c2p(1.5, 1.5, 2.8)), duration=1.5)   # the two sides follow C
        self.wait(1)
