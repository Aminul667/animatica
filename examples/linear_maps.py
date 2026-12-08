"""A matrix moving the plane: a shear, then a quarter turn. The basis vectors and a point ride along.

    animatica linear_maps.py -p
"""
from animatica import *  # noqa: F403


class LinearMaps(Scene):
    def construct(self):
        ax = Axes(x_range=(-6, 6, 1), y_range=(-4, 4, 1), x_length=12, y_length=8, grid=True,
                  grid_minor=False, tips=False)
        self.camera.frame(ax, margin=0.0)
        self.add(ax)
        plane = ax.plane()
        self.play(Create(plane), duration=1.5)

        i = ax.vector(1, 0, color=DEFAULT["red"], label=r"\hat\imath", direction="d", label_size=0.42)
        j = ax.vector(0, 1, color=DEFAULT["gold"], label=r"\hat\jmath", direction="l", label_size=0.42)
        p = ax.dot(2, 1, color=DEFAULT.text, label="P", direction="ur")
        self.play(Create(i), Create(j), Create(p), duration=1.0)

        shear = Tex(r"\begin{bmatrix} 1 & 1 \\ 0 & 1 \end{bmatrix}", height=0.6).move_to((-4.6, 0, 3.1))
        self.play(FadeIn(shear), duration=0.5)
        self.play(ApplyMatrix([[1, 1], [0, 1]], plane, i, j, p), duration=2.5)
        self.wait(0.6)

        turn = Tex(r"\begin{bmatrix} 0 & -1 \\ 1 & 0 \end{bmatrix}", height=0.6).move_to((-4.6, 0, 3.1))
        self.play(FadeOut(shear), FadeIn(turn), duration=0.5)
        self.play(ApplyMatrix([[0, -1], [1, 0]], plane, i, j, p), duration=2.5)
        self.wait(1)
