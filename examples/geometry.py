"""Lines between points, arrows, angles and circles.

    animatica geometry.py -p
"""
from animatica import *  # noqa: F403


def circumcentre(a, b, c):
    """Centre of the circle through three points of the screen plane (x, z)."""
    (ax, _, az), (bx, _, bz), (cx, _, cz) = a, b, c
    d = 2 * (ax * (bz - cz) + bx * (cz - az) + cx * (az - bz))
    ux = ((ax**2 + az**2) * (bz - cz) + (bx**2 + bz**2) * (cz - az) + (cx**2 + cz**2) * (az - bz)) / d
    uz = ((ax**2 + az**2) * (cx - bx) + (bx**2 + bz**2) * (ax - cx) + (cx**2 + cz**2) * (bx - ax)) / d
    return (ux, 0, uz)


class Geometry(Scene):
    def construct(self):
        self.camera.flat(center=(0, -0.3), width=11.5)
        pa, pb, pc = (-3, 0, -1.5), (2, 0, -1.5), (-3, 0, 1.6)
        A = Dot(pa, label="A", direction="dl", color=DEFAULT.text)
        B = Dot(pb, label="B", direction="dr", color=DEFAULT.text)
        C = Dot(pc, label="C", direction="ul", color=DEFAULT.text)
        self.play(Create(A), Create(B), Create(C), duration=0.8, lag=0.15)

        sides = [Line(A, B), Line(B, C), Line(C, A)]             # ends stay on the dots
        for s in sides:
            self.play(Create(s), duration=0.6)

        right = Angle(C, A, B)                                   # a right angle: a small square
        theta = Angle(A, B, C, label=r"\theta")
        self.play(Create(right), Create(theta), duration=0.8)

        width = Arrow((-3, 0, -2.1), (2, 0, -2.1), tips="both", color=DEFAULT["blue"])
        self.play(Create(width), duration=0.8)
        note = Tex(r"\text{hypotenuse}", height=0.42, color=DEFAULT["gold"]).move_to((2.6, 0, 1.4))
        bent = Arrow((1.6, 0, 1.25), (-0.35, 0, 0.25), bend=50, color=DEFAULT["gold"])
        self.play(FadeIn(note), Create(bent), duration=0.9)
        self.wait(0.6)

        self.play(*[FadeOut(m) for m in (right, theta, width, note, bent)], duration=0.5)
        new_c = (-1.2, 0, 1.9)
        self.play(MoveTo(C, new_c), duration=1.5)                # the two sides follow C
        self.wait(0.3)

        o = circumcentre(pa, pb, new_c)
        r = ((o[0] - pa[0]) ** 2 + (o[2] - pa[2]) ** 2) ** 0.5
        self.play(Create(Circle(o, r, color=DEFAULT["purple"])), duration=1.5)
        self.wait(1)
