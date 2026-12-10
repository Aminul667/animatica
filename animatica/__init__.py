"""Animatica: reusable building blocks for scripted Blender videos.

    from animatica import *

    class Intro(Scene):
        def construct(self):
            ax = Axes(x_range=(-1, 5, 1), y_range=(-1, 3, 1), numbers=True, labels=("x", "y"), grid=True)
            self.play(Create(ax), duration=2)
            self.wait(1)

Render with the command (see `animatica -h`):
    animatica intro.py Intro            preview (540p24)
    animatica intro.py Intro -qh -p     1080p60, then open it
    animatica intro.py Intro -s         last frame as a PNG
"""
try:
    import bpy  # noqa: F401  (only available inside Blender)
except ImportError:          # imported by the command-line tool: skip the Blender parts
    bpy = None

if bpy is not None:
    from .theme import Theme, DEFAULT, GLOW, FONTS, TIPS, rgba  # noqa: F401
    from .mob import Mob  # noqa: F401
    from .tex import Tex, Part  # noqa: F401
    from .axes import Axes, ThreeDAxes, NumberLine, Grid  # noqa: F401
    from .plot import Graph  # noqa: F401
    from .surface import Surface  # noqa: F401
    from .regions import Area, Riemann, Polygon  # noqa: F401
    from .shapes import Dot, DashedLine, Group  # noqa: F401
    from .lines import Line, Arrow, Arc, Circle, Angle, Vector, Path, LiveArrow, smooth  # noqa: F401
    from .marks import Box, Underline, Note  # noqa: F401
    from .counter import Number, Coords  # noqa: F401
    from .graphics import (Shape, RoundedRect, Wedge, Card, Pin, Pulse, PopIn, Drop, Reshape, Gauge, GaugeTo,  # noqa: F401
                           Compass, icon, car, person, crate, rounded_rect, circle, flat_material)
    from .linear import Plane, ApplyMatrix, MatrixTex  # noqa: F401
    from .animations import (Animation, Create, FadeIn, FadeOut, FadeTo, MoveCamera, OrbitCamera,  # noqa: F401
                             Write, LightUp, Transform, Refine, Indicate,
                             Count, MorphTo, MoveTo, Tug, Walk, Track, HeadToTail)
    from .scene import Scene, Camera  # noqa: F401
