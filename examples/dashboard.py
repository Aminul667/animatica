"""A speedometer (Gauge + GaugeTo), a Compass with a heading arrow, and a live coordinate label (Coords).

    animatica dashboard.py -p
    animatica dashboard.py --at 1.2,2.6,5
"""
import math

from animatica import *  # noqa: F403

DEFAULT.update(font="sans", graph_font="libertine", background="#0E1216", bloom=0.0, vignette=1.0, floor=False)
CYAN = "#2BD4EE"


class Dashboard(Scene):
    def construct(self):
        self.camera.flat(center=(0, 0), width=14)
        gauge = Gauge(max=120, unit="km/h", radius=2.2).move_to((-3.6, -0.3, 0.4))
        compass = Compass(radius=1.9).move_to((3.6, -0.3, 0.4))
        self.play(PopIn(gauge), duration=0.6)
        self.play(GaugeTo(gauge, 60), duration=1.5)                  # needle and readout together
        self.play(PopIn(compass), duration=0.6)
        a = math.radians(45)                                         # heading north-east
        tip = (3.6 + 1.45 * math.cos(a), -0.36, 0.4 + 1.45 * math.sin(a))
        heading = Arrow((3.6, -0.36, 0.4), tip, color=CYAN, stroke=0.06, glow=1.0).add_halo()
        self.play(Create(heading), duration=0.8)

        c = Coords(3, 5, decimals=1, height=0.5, color="#EF476F", theme=DEFAULT.graph).move_to((0, -0.3, -2.6))
        self.play(FadeIn(c), duration=0.4)
        self.play(*c.count(0, 2), duration=2.0)                      # (3.0, 5.0) -> (0.0, 2.0)
        self.wait(0.6)
