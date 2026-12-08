"""Flat graphics: icons, a pin that drops, pulse rings, a card, a car with a trail, a soft-glow arrow,
a filled angle. (The full scene these came from lives in the Linear Algebra project.)

    animatica graphics_demo.py -p
    animatica graphics_demo.py --at 2.2,5.5,8
"""
from animatica import *  # noqa: F403

DEFAULT.update(font="sans", background="#0E1216", bloom=0.0, vignette=1.0, floor=False)


class GraphicsDemo(Scene):
    def construct(self):
        self.camera.flat(center=(0, 0), width=12)
        a, b = (-3.5, -1.5), (3.0, 1.5)
        home = icon("home").move_to((a[0], -0.3, a[1]))
        store = icon("store").move_to((b[0], -0.3, b[1]))
        self.play(PopIn(home), PopIn(store), duration=0.6, lag=0.4)
        pin = Pin(color="red").move_to((b[0], -0.35, b[1] + 0.57))
        self.play(Drop(pin), duration=0.65)
        self.play(Create(Pulse((b[0], -0.28, b[1]), 0.65, color="red")), duration=1.2)

        auto = car().move_to((a[0] + 0.9, -0.32, a[1] + 0.4))
        auto.rotate(-24.8, "Y")
        trail = Line((a[0] + 0.9, -0.02, a[1] + 0.4), (b[0] - 0.9, -0.02, b[1] - 0.4), color="#8FA0B4",
                     stroke=0.05, glow=1.0)
        self.play(FadeIn(auto), duration=0.3)
        self.play(MoveTo(auto, (b[0] - 0.9, -0.32, b[1] - 0.4)), Create(trail), duration=2.5)
        self.play(FadeOut(auto), FadeOut(trail), duration=0.4)

        arrow = Arrow((a[0] + 0.7, -0.05, a[1] + 0.3), (b[0] - 0.75, -0.05, b[1] - 0.33), color="#2BD4EE",
                      stroke=0.07, glow=1.0).add_halo()
        self.play(Create(arrow), duration=1.2)
        self.play(Create(Arc((a[0], -0.06, a[1]), 2.2, 0, 24.8, color="gold", stroke=0.035, glow=1.0)),
                  FadeIn(Wedge((a[0], 0, a[1]), 2.2, 0, 24.8, "gold", opacity=0.16)), duration=0.7)
        self.play(PopIn(Card("Distance", "5 km").move_to((-1.2, -0.4, 1.6))), duration=0.5)
        self.wait(1)
