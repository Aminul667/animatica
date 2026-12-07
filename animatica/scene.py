"""Scene: timeline, camera, lights. Rendered with the `animatica` command.

Time is in seconds. Two ways to schedule, mixable:
    self.play(Create(ax))               # sequential: starts where the last one ended
    self.play(FadeIn(eq), at=12.5)      # timestamp: starts at 12.5 s (e.g. to match narration)
    self.mark("intro done")             # named marker on Blender's timeline (sync with your editor)
"""
import json
import math
import os

import bpy
from mathutils import Vector

from . import config, effects, fingerprint, render, report
from .geometry import empty, link
from .keys import key
from .theme import DEFAULT, rgba


class Camera:
    """The camera sits on a pivot ("rig") at the point it looks at:
        rig.location = target, rig rotation = (phi, 0, theta + 90 deg), camera at distance along the rig's Z.
    Angles are keyframed, so camera moves follow an arc around the target, never a straight cut.

    theta: angle around Z (-90 = from the front, looking along +Y); phi: down from straight above
    (90 = eye level). Perspective uses lens (mm); orthographic uses width (visible world units)."""

    def __init__(self, scene):
        self.scene = scene
        self.rig = empty("CameraRig")
        self.obj = link(bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")))
        self.obj.parent = self.rig
        self.obj.data.clip_end = 1000
        self.obj.data.sensor_width = 36
        self.obj["persp"] = 1          # read by drivers that keep 3D text evenly sized
        scene.bscene.camera = self.obj
        self.state = dict(theta=-90.0, phi=90.0, distance=50.0, target=(0.0, 0.0, 0.0), lens=50.0,
                          width=14.2, ortho=True)

    target = property(lambda self: self.rig)     # the empty the camera looks at

    # ------------------------------------------------------------ keyed state
    def _set_type(self, ortho):
        self.state["ortho"] = ortho
        self.obj.data.type = "ORTHO" if ortho else "PERSP"
        self.obj["persp"] = 0 if ortho else 1

    def _key(self, frame, ease="step", state=None):
        st = state or self.state
        key(self.rig, "location", frame, Vector(st["target"]), ease)
        key(self.rig, "rotation_euler", frame,
            Vector((math.radians(st["phi"]), 0.0, math.radians(st["theta"] + 90))), ease)
        key(self.obj, "location", frame, Vector((0, 0, st["distance"])), ease)
        key(self.obj.data, "lens", frame, st["lens"], ease)
        key(self.obj.data, "ortho_scale", frame, st["width"], ease)

    # ------------------------------------------------------------ setups (instant, at the current time)
    def flat(self, center=(0, 0), width=14.2):
        """2D view: orthographic, looking at the XZ plane. width = visible width in world units."""
        cx, cz = center
        self._set_type(True)
        self.state.update(theta=-90.0, phi=90.0, distance=50.0, target=(cx, 0.0, cz), width=width)
        self._key(self.scene.frame())
        return self

    def orbit(self, theta=-60, phi=65, distance=12, target=(0, 0, 0), lens=50, ortho=False, width=None):
        """3D view from angles around target. ortho=True: no perspective (width = visible width)."""
        self._set_type(ortho)
        self.state.update(theta=float(theta), phi=float(phi), distance=float(distance),
                          target=tuple(target), lens=float(lens))
        if width:
            self.state["width"] = float(width)
        self._key(self.scene.frame())
        return self

    def frame(self, *mobs, theta=None, phi=None, lens=None, ortho=None, margin=0.08):
        """Aim and zoom so the mobs fill the view (margin: free border, fraction of the frame).
        Angles / lens not given keep their current values. ortho: default perspective when angles
        are given (a 3D view), otherwise unchanged (e.g. frame(ax) on a flat 2D view)."""
        if ortho is None and (theta is not None or phi is not None):
            ortho = False
        if ortho is not None:
            self._set_type(ortho)
        st = self.state
        for k, v in (("theta", theta), ("phi", phi), ("lens", lens)):
            if v is not None:
                st[k] = float(v)
        st.update(self.fit(mobs, st, margin))
        self._key(self.scene.frame())
        return self

    # ------------------------------------------------------------ framing maths
    def basis(self, theta, phi):
        """(right, up, toward-camera) unit vectors for these angles."""
        th, ph = math.radians(theta), math.radians(phi)
        right = Vector((-math.sin(th), math.cos(th), 0))
        up = Vector((-math.cos(ph) * math.cos(th), -math.cos(ph) * math.sin(th), math.sin(ph)))
        back = Vector((math.sin(ph) * math.cos(th), math.sin(ph) * math.sin(th), math.cos(ph)))
        return right, up, back

    def fit(self, mobs, st, margin=0.08):
        """Target and distance (perspective) or width (ortho) that frame the mobs."""
        pts = _corners(mobs)
        if not pts:
            return {}
        r = self.scene.bscene.render
        aspect = r.resolution_x / r.resolution_y
        right, up, back = self.basis(st["theta"], st["phi"])
        keep = 1 - 2 * margin
        c = sum(pts, Vector()) / len(pts)
        if st["ortho"]:
            xs = [(p - c).dot(right) for p in pts]
            ys = [(p - c).dot(up) for p in pts]
            c = c + right * (max(xs) + min(xs)) / 2 + up * (max(ys) + min(ys)) / 2
            w = max((max(xs) - min(xs)) / keep, (max(ys) - min(ys)) * aspect / keep)
            return dict(target=tuple(c), width=max(w, 1e-3), distance=max(st["distance"], 50.0))
        tx = 18 / st["lens"] if aspect >= 1 else 18 / st["lens"] * aspect   # tan(half the horizontal fov)
        ty = tx / aspect
        d = 0.0
        for _ in range(4):        # distance to fit, then re-centre on the projected extents
            rel = [((p - c).dot(right), (p - c).dot(up), (p - c).dot(back)) for p in pts]
            d = max(max(z + abs(x) / (tx * keep), z + abs(y) / (ty * keep)) for x, y, z in rel)
            sx = [x / (d - z) for x, y, z in rel]
            sy = [y / (d - z) for x, y, z in rel]
            c = c + right * (max(sx) + min(sx)) / 2 * d + up * (max(sy) + min(sy)) / 2 * d
        return dict(target=tuple(c), distance=d)


def _world(o):
    """World matrix from the parent chain (matrix_world is stale for objects still hidden)."""
    m = o.matrix_basis
    while o.parent is not None:
        m = o.parent.matrix_basis @ o.matrix_parent_inverse @ m
        o = o.parent
    return m


def _corners(mobs):
    """World-space bounding-box corners of everything in the mobs."""
    pts = []
    for m in mobs:
        for o in m.parts:
            w = _world(o)
            if o.type == "CURVE":         # a hidden curve's bound_box is a dummy: use its points
                for sp in o.data.splines:
                    pts += [w @ Vector(p.co[:3]) for p in sp.points]
                    pts += [w @ p.co for p in sp.bezier_points]
            elif o.type in ("MESH", "FONT", "SURFACE"):
                pts += [w @ Vector(co) for co in o.bound_box]
    return pts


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
        self.t_end = 0.0       # latest end of anything, background animations included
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

    def play(self, *animations, duration=1.0, at=None, lag=0.0, background=False):
        """Run animations together. at: start time in seconds (default: now).
        lag: delay between successive animations, as a fraction of each one's duration.
        background: don't advance the timeline, so the next play() starts alongside
        (e.g. a slow camera orbit under the rest of the video)."""
        start = self.t if at is None else at
        end = start
        for i, a in enumerate(animations):
            d = a.duration or duration
            s0 = start + i * lag * d
            a.apply(self, self.frame(s0), max(self.frame(s0) + 1, self.frame(s0 + d)))
            end = max(end, s0 + d)
        if not background:
            self.t = max(self.t, end)
        self.t_end = max(self.t_end, end)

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
        effects.finish(self)
        s = self.bscene
        s.frame_start, s.frame_end = 1, max(2, self.frame(max(self.t, self.t_end)))
        return self

    def output(self, media_dir, last_frame=False, at=None, video=True, keep_frames=False, force=False):
        """Used by the `animatica` command. Writes into media/<SceneName>/:
           <SceneName>.blend, <quality>.mp4 (e.g. 1080p60.mp4), stills/t03.50s.png
        An output whose scene fingerprint matches its last render (and still exists) is skipped,
        unless force."""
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
        cache = _Cache(out)
        times = list(at or [])
        if last_frame:
            times.append((s.frame_end - 1) / self.fps)
        if times:
            frames = [self.frame(t) for t in times]
            paths = [render.still_path(os.path.join(out, "stills"), f, self.fps) for f in frames]
            todo = []
            for f, p in zip(frames, paths):
                fp = fingerprint.scene_fingerprint(s, ("still", f))
                if not force and cache.fresh(p, fp):
                    print("ANIMATICA_SKIP still", p, flush=True)
                    print("ANIMATICA_RESULT still", p, flush=True)
                else:
                    todo.append((f, p, fp))
            for (f, p, fp), done in zip(todo, render.stills(s, [f for f, _, _ in todo], os.path.join(out, "stills"),
                                                            self.fps)):
                cache.store(p, fp)
                print("ANIMATICA_RESULT still", done, flush=True)
        elif video:
            mp4 = os.path.join(out, q["name"] + ".mp4")
            fp = fingerprint.scene_fingerprint(s, ("video",))
            if not force and not keep_frames and cache.fresh(mp4, fp):
                print("ANIMATICA_SKIP video", mp4, flush=True)
            else:
                render.video(s, mp4, keep_frames=keep_frames)
                cache.store(mp4, fp)
            print("ANIMATICA_RESULT video", mp4, flush=True)


class _Cache:
    """media/<Scene>/.animatica_cache.json: output file -> fingerprint of the scene that made it."""

    def __init__(self, folder):
        self.path = os.path.join(folder, ".animatica_cache.json")
        try:
            with open(self.path, encoding="utf-8") as fh:
                self.data = json.load(fh)
        except (OSError, ValueError):
            self.data = {}

    def fresh(self, output, fp):
        return os.path.isfile(output) and self.data.get(os.path.basename(output)) == fp

    def store(self, output, fp):
        self.data[os.path.basename(output)] = fp
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh, indent=1)
