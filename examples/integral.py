"""The definite integral as a limit of rectangles (one minute).

    animatica integral.py -qh -p

Timed to this narration (seconds):
  0  Take the curve y = x^2 ... and the area beneath it between zero and one.
  2  The simplest approach is to use rectangles. Two strips, each half wide, each rectangle reaching
     up to meet the curve at its right edge, give heights 1/4 and 1, total area about 0.625.
 17  With four strips the total drops to about 0.47, with 10 strips to 0.385, with 100 to 0.338.
 26  Each time the overshoot shrinks and the numbers close in on exactly 1/3. With infinitely many
     rectangles, each infinitely thin, the approximation becomes exact.
 34  That is the definite integral: a shape divided into pieces too thin to see, added back together.
 41  The idea is old. Archimedes used a version of this slicing more than 2,000 years ago to find
     the area inside a parabola.
 49  The decisive step came in the late 1600s, when Newton and Leibniz each found the same shortcut,
     now called the fundamental theorem of calculus.
"""
from mathutils import Vector

from animatica import *  # noqa: F403

DEFAULT.update(**GLOW)          # the glowing look (remove this line for the plain one)

ORANGE = DEFAULT["orange"]


def f(x):
    return x * x


class DefiniteIntegral(Scene):
    def value(self, latex, left, z, height=0.75, color=ORANGE):
        """A number whose left edge sits at x = left (so swapped numbers line up)."""
        t = Tex(latex, height=height, color=color)
        return t.move_to((left + t.width / 2, 0, z))

    def swap(self, old, latex, left, z, at, height=0.75):
        """The old number rises out, then the new one rises in from below."""
        new = self.value(latex, left, z, height)
        self.play(FadeOut(old, shift=(0, 0, 0.3)), at=at, duration=0.35)
        self.play(FadeIn(new, shift=(0, 0, 0.3)), at=at + 0.3, duration=0.45)
        return new

    def construct(self):
        self.camera.flat(center=(0, 0), width=14.2)

        # ---------------------------------------------------------------- 0 s: the curve and the area
        ax = Axes(x_range=(0, 1.2, 0.5), y_range=(0, 1.2, 0.5), x_length=6.2, y_length=6.2,
                  numbers=True, number_format="{:.1f}", grid=True, grid_minor=False)
        ax.move_to((-6.0, 0, -3.3))
        self.play(Create(ax), duration=1.6)
        curve = ax.plot(f)
        self.play(Create(curve), at=0.8, duration=1.8)
        label = Tex(r"y = x^2", height=0.6, color=curve.color)
        label.move_to(ax.c2p(0.55, 1.12))
        self.play(FadeIn(label, shift=(0, 0, 0.2)), at=2.0, duration=0.8)

        area = ax.area(f, 0, 1, color=curve.color)
        edge = DashedLine(ax.c2l(1, 0), ax.c2l(1, 1), parent=ax.root, theme=ax.theme)
        self.play(Create(area), Create(edge), at=2.6, duration=1.6)
        integral = Tex(r"\int_0^1 x^2\,dx = \color{orange}{?}", height=0.8).move_to((3.4, 0, 2.7))
        self.play(Write(integral), at=3.4, duration=1.8)

        # ---------------------------------------------------------------- 5.5 s: two rectangles
        r = ax.riemann(f, 0, 1, n=2)
        self.play(FadeOut(area), at=6.0, duration=1.0)
        self.play(Create(r), at=6.0, duration=2.2)
        dots = [ax.dot(0.5, 0.25, color="#FFFFFF"), ax.dot(1, 1, color="#FFFFFF")]
        self.play(*[Create(d) for d in dots], at=9.0, duration=0.6, lag=0.3)
        heights = [Tex(r"\tfrac14", height=0.55, color=ORANGE).move_to(ax.c2p(0.25, 0.25) + Vector((0, 0, 0.42))),
                   Tex(r"1", height=0.55, color=ORANGE).move_to(ax.c2p(0.75, 1) + Vector((0, 0, -0.4)))]
        self.play(*[FadeIn(h, shift=(0, 0, 0.15)) for h in heights], at=10.0, duration=0.8, lag=0.4)

        n_label = Tex(r"n =", height=0.75).move_to((2.6, 0, 1.1))
        n_left = 2.6 + n_label.width / 2 + 0.25
        n_val = self.value("2", n_left, 1.1)
        self.play(Write(n_label), FadeIn(n_val), at=11.0, duration=1.0)
        a_label = Tex(r"\text{area} \approx", height=0.75).move_to((2.9, 0, -0.3))
        a_left = 2.9 + a_label.width / 2 + 0.25
        a_val = self.value("0.625", a_left, -0.3, height=0.85)
        self.play(Write(a_label), at=13.0, duration=1.0)
        self.play(Write(a_val), at=14.0, duration=1.2)

        # ---------------------------------------------------------------- 17 s: 4, 10, 100 strips
        self.play(*[FadeOut(m) for m in dots + heights], at=16.6, duration=0.5)
        for at, n, total in ((17.2, 4, "0.469"), (20.2, 10, "0.385"), (23.2, 100, "0.338")):
            finer = ax.riemann(f, 0, 1, n=n)
            self.play(Refine(r, finer), at=at, duration=1.6)
            r = finer
            n_val = self.swap(n_val, str(n), n_left, 1.1, at=at + 0.2)
            a_val = self.swap(a_val, total, a_left, -0.3, at=at + 0.9, height=0.85)

        # ---------------------------------------------------------------- 26 s: closing in on 1/3
        a_val = self.swap(a_val, "0.3333", a_left, -0.3, at=27.0, height=0.85)
        n_val = self.swap(n_val, r"\infty", n_left, 1.1, at=30.0)
        smooth = ax.area(f, 0, 1, color=ORANGE, opacity=0.35)
        self.play(FadeOut(r), FadeIn(smooth), at=30.4, duration=2.0)
        a_val = self.swap(a_val, r"\tfrac13", a_left, -0.3, at=32.0, height=0.85)

        # ---------------------------------------------------------------- 34 s: that is the integral
        result = Tex(r"\int_0^1 x^2\,dx = \color{orange}{\tfrac13}", height=0.8).move_to((3.4, 0, 2.7))
        self.play(Transform(integral, result), at=34.0, duration=1.4)
        self.play(FadeOut(n_label), FadeOut(n_val), FadeOut(a_label), FadeOut(a_val), at=35.6, duration=0.8)
        self.play(FadeOut(ax), FadeOut(curve), FadeOut(label), FadeOut(smooth), FadeOut(edge), FadeOut(result),
                  at=40.0, duration=1.0)

        # ---------------------------------------------------------------- 41 s: Archimedes' triangles
        pa = Axes(x_range=(-1.25, 1.25, 1), y_range=(0, 1.25, 1), x_length=7.5, y_length=6.4, tips=False)
        pa.move_to((0, 0, -3.3))
        self.play(Create(pa), at=41.2, duration=1.2)
        parabola = pa.plot(f)
        self.play(Create(parabola), at=41.8, duration=1.6)
        chords = [(-1.0, 1.0)]
        colors = [ORANGE, DEFAULT["purple"], DEFAULT["blue"], DEFAULT["red"]]
        tris = []
        at = 43.6
        for gen, color in enumerate(colors):
            new = []
            pieces = []
            for p, q in chords:
                m = (p + q) / 2
                pieces.append(pa.polygon([(p, f(p)), (q, f(q)), (m, f(m))], color=color, opacity=0.4))
                new += [(p, m), (m, q)]
            self.play(*[Create(t) for t in pieces], at=at, duration=1.3 - 0.15 * gen)
            tris += pieces
            chords = new
            at += 1.5 - 0.15 * gen
        self.play(FadeOut(pa), FadeOut(parabola), *[FadeOut(t) for t in tris], at=49.2, duration=1.0)

        # ---------------------------------------------------------------- 49 s: the shortcut
        s1 = Tex(r"\int_0^1 x^2\,dx", height=1.0).move_to((0, 0, 0.2))
        self.play(Write(s1), at=50.4, duration=1.4)
        s2 = Tex(r"\int_0^1 x^2\,dx = \left[\frac{x^3}{3}\right]_0^1", height=1.0).move_to((0, 0, 0.2))
        self.play(Transform(s1, s2), at=52.6, duration=1.5)
        s3 = Tex(r"\int_0^1 x^2\,dx = \left[\frac{x^3}{3}\right]_0^1 = \color{orange}{\frac13}",
                 height=1.0).move_to((0, 0, 0.2))
        self.play(Transform(s2, s3), at=55.6, duration=1.5)
        self.wait(60.0 - self.t)
