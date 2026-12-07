"""Mob: the base of everything visible.

    root   an empty; position / scale / rotate the whole mob through it
    parts  renderable objects (hidden until an animation or scene.add reveals them)
    mats   materials whose Alpha fades drive
"""
import math

from mathutils import Vector

from .geometry import empty
from .keys import key
from .materials import alpha_socket


class Mob:
    def __init__(self, name="Mob"):
        self.name = name
        self.root = empty(name)
        self.parts = []
        self.mats = []
        self.opacity = 1.0
        self._alpha = None

    # ------------------------------------------------------------ building
    def _add(self, obj, mat=None, parent=None):
        obj.parent = parent or self.root
        if mat is not None:
            if getattr(obj, "data", None) is not None and hasattr(obj.data, "materials"):
                obj.data.materials.clear()
                obj.data.materials.append(mat)
            if mat not in self.mats:
                self.mats.append(mat)
        for prop in ("hide_render", "hide_viewport"):
            setattr(obj, prop, True)
            obj.keyframe_insert(prop, frame=0)
        self.parts.append(obj)
        return obj

    def adopt(self, other):
        """Make another mob part of this one: it then moves and fades with it."""
        other.root.parent = self.root
        self.parts += other.parts
        self.mats += [m for m in other.mats if m not in self.mats]
        return other

    # ------------------------------------------------------------ placement (immediate)
    def move_to(self, point):
        self.root.location = point
        return self

    def shift(self, v):
        self.root.location = self.root.location + Vector(v)
        return self

    def scale(self, s):
        self.root.scale = (s, s, s) if isinstance(s, (int, float)) else s
        return self

    def rotate(self, degrees, axis="Z"):
        r = list(self.root.rotation_euler)
        r["XYZ".index(axis)] += math.radians(degrees)
        self.root.rotation_euler = r
        return self

    def face_camera(self, camera_obj):
        """Keep facing the camera (labels in 3D)."""
        c = self.root.constraints.new("TRACK_TO")
        c.target = camera_obj
        c.track_axis = "TRACK_Z"
        c.up_axis = "UP_Y"
        return self

    # ------------------------------------------------------------ keyed state (used by animations)
    def _visible(self, frame, on, parts=None):
        for o in parts or self.parts:
            for prop in ("hide_render", "hide_viewport"):
                setattr(o, prop, not on)
                o.keyframe_insert(prop, frame=frame)

    def _fade(self, frame, value, mats=None, ease="smooth"):
        for m in mats or self.mats:
            key(alpha_socket(m), "default_value", frame, value, ease)
        if mats is None:
            self._alpha = value

    def alpha_now(self):
        return self.opacity if self._alpha is None else self._alpha

    # ------------------------------------------------------------ default Create = fade in
    def create(self, f0, f1, ease):
        self._visible(f0, True)
        self._fade(f0, 0.0)
        self._fade(f1, self.opacity, ease=ease)
