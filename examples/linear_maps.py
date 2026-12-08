"""A matrix moving the plane: a shear, then a quarter turn. The basis vectors and a point ride along.
Every grid line keeps the colour of where it started, so you can follow it; the matrix columns
wear the colours of the basis vectors (a column is where that vector lands).

    animatica linear_maps.py -p
"""
from animatica import *  # noqa: F403

I_COL, J_COL = "green", "purple"          # basis colours: not in the plane's red-gold-blue gradient


class LinearMaps(Scene):
    def construct(self):
        self.camera.flat(center=(1.6, 0), width=15.5)
        ax = Axes(x_range=(-6, 6, 1), y_range=(-4, 4, 1), x_length=12, y_length=8, grid=True,
                  grid_minor=False, tips=False)
        self.add(ax)
        plane = ax.plane()
        self.play(Create(plane), duration=1.5)

        i = ax.vector(1, 0, color=DEFAULT[I_COL], label=r"\hat\imath", direction="d", label_size=0.42)
        j = ax.vector(0, 1, color=DEFAULT[J_COL], label=r"\hat\jmath", direction="l", label_size=0.42)
        p = ax.dot(2, 1, color=DEFAULT.text, label="P", direction="ur")
        self.play(Create(i), Create(j), Create(p), duration=1.0)

        shear = MatrixTex([[1, 1], [0, 1]], colors=(I_COL, J_COL)).move_to((7.6, 0, 2.6))
        self.play(FadeIn(shear), duration=0.5)
        self.play(ApplyMatrix([[1, 1], [0, 1]], plane, i, j, p), duration=2.5)
        self.wait(0.6)

        turn = MatrixTex([[0, -1], [1, 0]], colors=(I_COL, J_COL)).move_to((7.6, 0, 0.6))
        self.play(FadeIn(turn), duration=0.5)
        self.play(ApplyMatrix([[0, -1], [1, 0]], plane, i, j, p), duration=2.5)
        self.wait(1)
