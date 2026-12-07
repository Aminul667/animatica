"""Side-by-side comparison of axis styles (font + tip + number style), to choose the default theme.

  animatica style_compare.py -qh -s
"""

from animatica import *  # noqa: F403

NUMBERS = dict(number_italic=True, number_scale=0.78, number_color="#7D8597")

STYLES = [
    ("A", "Euler, open chevron", Theme(font="euler", tip="chevron", **NUMBERS)),
    ("B", "Libertine, slim arrow", Theme(font="libertine", tip="slim", **NUMBERS)),
    ("C", "Fira Sans, dot", Theme(font="sans", tip="dot", **NUMBERS)),
    ("D", "Fourier, no tip", Theme(font="fourier", tip="none", **NUMBERS)),
]
ORIGINS = [(0, 0, 0), (8.5, 0, 0), (0, 0, -6.6), (8.5, 0, -6.6)]


class StyleCompare(Scene):
    def construct(self):
        self.camera.flat(center=(5.95, -1.85), width=22.5)
        anims = []
        for (letter, name, theme), (ox, oy, oz) in zip(STYLES, ORIGINS):
            ax = Axes(x_range=(-1, 4, 1), y_range=(-1, 3, 1), numbers=True, labels=("x", "y"), theme=theme)
            ax.move_to((ox, oy, oz))
            caption = Tex(rf"\textbf{{{letter}}}\;\; \text{{{name}}}", height=0.36, theme=theme)
            caption.move_to((ox + 1.6, oy, oz + 4.05))
            sample = Tex(r"f(x) = \sin x + \tfrac{1}{2}x^2", height=0.42, theme=theme,
                         color=theme.color(1)).move_to((ox + 2.3, oy, oz + 2.4))
            anims += [Create(ax), FadeIn(caption), FadeIn(sample)]
        self.play(*anims, duration=1.2)
        self.wait(1)


