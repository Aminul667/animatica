"""Scene: timeline, camera, lights. Rendered with the `animatica` command.

Time is in seconds. Two ways to schedule, mixable:
    self.play(Create(ax))               # sequential: starts where the last one ended
    self.play(FadeIn(eq), at=12.5)      # timestamp: starts at 12.5 s (e.g. to match narration)
    self.mark("intro done")             # named marker on Blender's timeline (sync with your editor)
"""
import math
import os

import bpy
from mathutils import Vector

from . import config, render, report
from .geometry import empty, link
from .keys import key
from .theme import DEFAULT, rgba


class Camera:
    def __init__(self, scene):
        self.scene = scene
        self.obj = link(bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")))
        self.obj.data.clip_end = 1000
        self.obj.data.sensor_width = 36
        scene.bscene.camera = self.obj
        self.target = empty("CameraTarget")
        c = self.obj.constraints.new("TRACK_TO")
        c.target = self.target
        c.track_axis, c.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"

    def _key(self, location, target):
        f = self.scene.frame()
        key(self.obj, "location", f, Vector(location), "step")
        key(self.target, "location", f, Vector(target), "step")

    def flat(self, center=(0, 0), width=14.2):
        """2D view: orthographic, looking at the XZ plane. width = visible width in world units."""
        cx, cz = center
        self.obj.data.type = "ORTHO"
        self.obj.data.ortho_scale = width
        self._key((cx, -50, cz), (cx, 0, cz))
        return self

    def orbit(self, theta=-60, phi=65, distance=12, target=(0, 0, 0), lens=50):
        """3D view. theta: angle around Z (-90 = from the front); phi: down from straight above
        (90 = eye level); distance from target."""
        th, ph = math.radians(theta), math.radians(phi)
        t = Vector(target)
        pos = t + distance * Vector((math.sin(ph) * math.cos(th), math.sin(ph) * math.sin(th), math.cos(ph)))
        self.obj.data.type = "PERSP"
        self.obj.data.lens = lens
        self._key(pos, t)
        return self


class Scene:
    def __init__(self, theme=DEFAULT, fps=None, resolution=None, engine="EEVEE"):
        """fps / resolution default to the chosen quality (-ql, -qp, -qm, -qh, -qk)."""
        q = config.preset()
        fps = fps or q["fps"]
        resolution = resolution or q["resolution"]
        self.theme, self.fps, self.engine = theme, fps, engine
        self._clear()
        s = self.bscene = bpy.context.scene
        s.render.fps = fps
        s.render.resolution_x, s.render.resolution_y = resolution
        s.view_settings.view_transform = "Standard"
        s.view_settings.look = "None"
        w = bpy.data.worlds.new("World")
        s.world = w
        w.use_nodes = True
        w.node_tree.nodes["Background"].inputs["Color"].default_value = rgba(theme.background)
        for name, energy, rot in (("Key", 3.0, (45, 10, 30)), ("Fill", 0.8, (60, 0, 200))):
            light = link(bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN")))
            light.data.energy = energy
            light.rotation_euler = tuple(math.radians(a) for a in rot)
        for m in list(s.timeline_markers):
            s.timeline_markers.remove(m)
        self.t = 0.0
        self.camera = Camera(self)
        self.camera.flat()

    @staticmethod
    def _clear():
        """Empty the current file so a script can be re-run (CLI or Blender's Scripting tab)."""
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        for coll in (bpy.data.collections,):
            for c in list(coll):
                coll.remove(c)
        bpy.data.orphans_purge(do_recursive=True)

    # ------------------------------------------------------------ time
    def frame(self, t=None):
        return 1 + round((self.t if t is None else t) * self.fps)

    def play(self, *animations, duration=1.0, at=None, lag=0.0):
        """Run animations together. at: start time in seconds (default: now).
        lag: delay between successive animations, as a fraction of each one's duration."""
        start = self.t if at is None else at
        end = start
        for i, a in enumerate(animations):
            d = a.duration or duration
            s0 = start + i * lag * d
            a.apply(self, self.frame(s0), max(self.frame(s0) + 1, self.frame(s0 + d)))
            end = max(end, s0 + d)
        self.t = max(self.t, end)

    def wait(self, seconds=1.0):
        self.t += seconds

    def mark(self, name, at=None):
        self.bscene.timeline_markers.new(name, frame=self.frame(at))

    def add(self, *mobs, at=None):
        for m in mobs:
            m._visible(self.frame(at), True)

    def remove(self, *mobs, at=None):
        for m in mobs:
            m._visible(self.frame(at), False)

    # ------------------------------------------------------------ entry point
    def construct(self):
        raise NotImplementedError("Write your video in construct()")

    def build(self):
        """Construct the scene and set the frame range. In Blender's Scripting tab, end your
        script with  MyScene().build()  to (re)build it live."""
        self.construct()
        s = self.bscene
        s.frame_start, s.frame_end = 1, max(2, self.frame())
        return self

    def output(self, media_dir, last_frame=False, at=None, video=True, keep_frames=False):
        """Used by the `animatica` command. Writes into media/<SceneName>/:
           <SceneName>.blend, <quality>.mp4 (e.g. 1080p60.mp4), stills/t03.50s.png"""
        s = self.bscene
        name = type(self).__name__
        q = config.preset()
        out = os.path.join(media_dir, name)
        os.makedirs(out, exist_ok=True)
        render.configure(s, self.engine, q)
        report.stage("Saving .blend")
        bpy.context.preferences.filepaths.save_version = 0      # no .blend1 backup files
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, name + ".blend"))
        print(f"ANIMATICA built {name}: {self.t:.2f}s, {s.frame_end} frames, {q['name']}", flush=True)
        print("ANIMATICA_RESULT blend", os.path.join(out, name + ".blend"), flush=True)
        times = list(at or [])
        if last_frame:
            times.append((s.frame_end - 1) / self.fps)
        if times:
            for p in render.stills(s, [self.frame(t) for t in times], os.path.join(out, "stills"), self.fps):
                print("ANIMATICA_RESULT still", p, flush=True)
        elif video:
            mp4 = render.video(s, os.path.join(out, q["name"] + ".mp4"), keep_frames=keep_frames)
            print("ANIMATICA_RESULT video", mp4, flush=True)
