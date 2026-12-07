"""Animations: each writes keyframes between two frames when the scene plays it.
New ones get added here when a video needs them."""
from mathutils import Vector

from .keys import key


class Animation:
    def __init__(self, mob, duration=None, ease="smooth"):
        self.mob = mob
        self.duration = duration      # seconds; None = use the play() duration
        self.ease = ease

    def apply(self, scene, f0, f1):
        raise NotImplementedError


class Create(Animation):
    """Draw the mob in its natural way (axes grow, others fade in)."""

    def apply(self, scene, f0, f1):
        self.mob.create(f0, f1, self.ease)


class FadeIn(Animation):
    def __init__(self, mob, shift=None, **kw):
        super().__init__(mob, **kw)
        self.offset = Vector(shift) if shift else None

    def apply(self, scene, f0, f1):
        m = self.mob
        m._visible(f0, True)
        m._fade(f0, 0.0)
        m._fade(f1, m.opacity, ease=self.ease)
        if self.offset is not None:
            end = m.root.location.copy()
            key(m.root, "location", f0, end - self.offset, self.ease)
            key(m.root, "location", f1, end, self.ease)


class FadeOut(Animation):
    def __init__(self, mob, shift=None, **kw):
        super().__init__(mob, **kw)
        self.offset = Vector(shift) if shift else None

    def apply(self, scene, f0, f1):
        m = self.mob
        m._fade(f0, m.alpha_now())
        m._fade(f1, 0.0, ease=self.ease)
        m._visible(f1 + 1, False)
        if self.offset is not None:
            start = m.root.location.copy()
            key(m.root, "location", f0, start, self.ease)
            key(m.root, "location", f1, start + self.offset, self.ease)
            m.root.location = start
