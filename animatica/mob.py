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

    def face_camera(self, camera, even_size=True, priority=None):
        """Keep facing the camera (labels in 3D). camera: a Scene's Camera or the camera object.
        even_size: under perspective, scale with distance from the camera so near and far text
        look the same size (it still grows and shrinks with zooming, like the rest of the scene).
        priority: let the scene move this text out of the way when it would overlap other text
        on screen (higher wins; see declutter.py)."""
        cam = getattr(camera, "obj", camera)
        c = self.root.constraints.new("TRACK_TO")
        c.target = cam
        c.track_axis = "TRACK_Z"
        c.up_axis = "UP_Y"
        if even_size and cam.parent is not None:
            # scale a child "size" empty, never the root: a driver that reads the root's own
            # position to set the root's own scale would be a dependency loop
            size = empty(self.name + "Size")
            self.root["show"] = 1.0              # shrinks the text away when keyed to 0 (declutter)
            size.parent = self.root
            for o in self.parts:
                if o.parent == self.root:
                    o.parent = size
            for i in range(3):
                drv = size.driver_add("scale", i).driver
                drv.type = "SCRIPTED"
                for name, a, b in (("d", self.root, cam), ("r", cam, cam.parent)):
                    v = drv.variables.new()
                    v.name, v.type = name, "LOC_DIFF"
                    v.targets[0].id, v.targets[1].id = a, b
                v = drv.variables.new()
                v.name, v.type = "p", "SINGLE_PROP"
                v.targets[0].id_type, v.targets[0].id, v.targets[0].data_path = "OBJECT", cam, '["persp"]'
                v = drv.variables.new()
                v.name, v.type = "s", "SINGLE_PROP"
                v.targets[0].id_type, v.targets[0].id, v.targets[0].data_path = "OBJECT", self.root, '["show"]'
                drv.expression = "(d / max(r, 0.000001) if p else 1) * s"   # never divide by 0: a driver that fails once stays off
            if priority is not None:
                from . import declutter
                declutter.mark(self, size, priority)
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
