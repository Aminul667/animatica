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


class MoveCamera(Animation):
    """Move the scene camera to new angles / distance / target, along an arc around the target.
        self.play(MoveCamera(theta=30, phi=50), duration=3)
        self.play(MoveCamera(frame=[ax]), duration=2)       # re-frame onto mobs (from the end angles)
    Anything not given stays as it is."""

    def __init__(self, theta=None, phi=None, distance=None, target=None, lens=None, width=None,
                 frame=None, margin=0.08, **kw):
        super().__init__(None, **kw)
        self.change = dict(theta=theta, phi=phi, distance=distance, target=target, lens=lens, width=width)
        self.frame_mobs, self.margin = frame, margin

    def _end_state(self, cam):
        st = dict(cam.state)
        st.update({k: (tuple(v) if k == "target" else float(v)) for k, v in self.change.items() if v is not None})
        if self.frame_mobs:
            st.update(cam.fit(self.frame_mobs, st, self.margin))
        return st

    def apply(self, scene, f0, f1):
        cam = scene.camera
        end = self._end_state(cam)
        cam._key(f0, self.ease)
        cam._key(f1, self.ease, end)
        cam.state = end


class OrbitCamera(MoveCamera):
    """Turn the camera around its target by `degrees` (positive = counter-clockwise seen from above).
        self.play(OrbitCamera(90), duration=4)
        self.play(OrbitCamera(360, ease="linear"), duration=20, background=True)   # slow ambient spin"""

    def __init__(self, degrees=90, phi=None, **kw):
        super().__init__(phi=phi, **kw)
        self.degrees = degrees

    def _end_state(self, cam):
        self.change["theta"] = cam.state["theta"] + self.degrees
        return super()._end_state(cam)
