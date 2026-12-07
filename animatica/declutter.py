"""Keep 3D text from piling up on screen.

Camera-facing text (axis numbers and labels, point labels) is marked with a priority. Once the
whole video is built and the camera's path is known, run() steps through it, finds text that
would overlap on screen, and smoothly shrinks the less important one away until the overlap is
over. Higher priority wins (axis labels > point labels > numbers); between equals, the text
nearer the camera stays. The result is ordinary keyframes on each text's ["show"] property.
"""
import bpy
from bpy_extras.object_utils import world_to_camera_view

PROP = "declutter"
RAMP = 0.2          # seconds to shrink away / come back
MIN_GAP = 0.25      # ignore shows/hides shorter than this (seconds): no flicker
PAD = 0.006         # extra space between texts, as a fraction of the frame height


def mark(tex, size, priority):
    """Called by Mob.face_camera: size is the Size empty whose scale the show factor multiplies."""
    tex.root[PROP] = float(priority)
    tex.root["dc_w"] = tex.width / tex.root.scale[0]
    tex.root["dc_h"] = tex.height / tex.root.scale[0]
    tex.root["dc_size"] = size.name


def _items():
    out = []
    for o in bpy.data.objects:
        if PROP in o and o.get("dc_size") in bpy.data.objects:
            parts = [c for c in o.children_recursive if c.type in ("CURVE", "FONT", "MESH")]
            if parts:
                out.append((o, bpy.data.objects[o["dc_size"]], parts[0]))
    return out


def _box(scene, cam, root, size, aspect):
    """Screen box (x0, y0, x1, y1) in frame-height units, and depth; None if behind the camera."""
    c = root.matrix_world.translation
    v = world_to_camera_view(scene, cam, c)
    if v.z <= 0:
        return None
    s = size.matrix_world.to_scale()[0]
    hw, hh = root["dc_w"] / 2 * s, root["dc_h"] / 2 * s
    m = cam.matrix_world.to_3x3()
    right, up = m.col[0].normalized(), m.col[1].normalized()
    vx = world_to_camera_view(scene, cam, c + right * hw)
    vy = world_to_camera_view(scene, cam, c + up * hh)
    dx, dy = abs(vx.x - v.x) * aspect, abs(vy.y - v.y)
    x, y = v.x * aspect, v.y
    return (x - dx, y - dy, x + dx, y + dy), v.z


def _overlap(a, b):
    return a[0] < b[2] + PAD and b[0] < a[2] + PAD and a[1] < b[3] + PAD and b[1] < a[3] + PAD


def run(scene):
    items = _items()
    if len(items) < 2:
        return
    bs = scene.bscene
    cam = bs.camera
    aspect = bs.render.resolution_x / bs.render.resolution_y
    fps = scene.fps
    step = max(1, round(fps / 12))
    last = max(2, scene.frame(max(scene.t, scene.t_end)))
    frames = list(range(1, last + 1, step))
    if frames[-1] != last:
        frames.append(last)
    shown = {o.name: [] for o, _, _ in items}
    keep_frame = bs.frame_current
    for f in frames:
        bs.frame_set(f)
        boxes = []
        for root, size, part in items:
            if part.hide_render:
                shown[root.name].append(True)     # not on screen: nothing to decide
                continue
            b = _box(bs, cam, root, size, aspect)
            if b is None:
                shown[root.name].append(True)
                continue
            boxes.append((-root[PROP], b[1], root.name, b[0]))
        boxes.sort()
        kept = []
        verdict = {}
        for _, _, name, box in boxes:
            ok = not any(_overlap(box, k) for k in kept)
            verdict[name] = ok
            if ok:
                kept.append(box)
        for root, _, _ in items:
            if root.name in verdict:
                shown[root.name].append(verdict[root.name])
    bs.frame_set(keep_frame)

    ramp = max(1, round(RAMP * fps))
    min_run = max(1, round(MIN_GAP * fps / step))
    for root, _, _ in items:
        seq = _smooth(shown[root.name], min_run)
        if all(seq):
            continue
        _key(root, frames[0], 1.0 if seq[0] else 0.0)
        for i in range(1, len(seq)):
            if seq[i] != seq[i - 1]:
                f = frames[i]
                if not seq[i]:          # becomes hidden: be gone by the time the overlap starts
                    _key(root, max(1, f - ramp), 1.0)
                    _key(root, f, 0.0)
                else:                   # free again: come back
                    _key(root, frames[i - 1], 0.0)
                    _key(root, frames[i - 1] + ramp, 1.0)


def _smooth(seq, min_run):
    """Don't pop back in for a moment between two overlaps: fill short shown gaps. (A short
    overlap is still hidden: overlapping text is worse than a quick dip.)"""
    seq = list(seq)
    i = 0
    while i < len(seq):
        j = i
        while j < len(seq) and seq[j] == seq[i]:
            j += 1
        if seq[i] and i > 0 and j < len(seq) and j - i < min_run:
            for k in range(i, j):
                seq[k] = seq[i - 1]
        i = j
    return seq


def _key(root, frame, value):
    root["show"] = value
    root.keyframe_insert('["show"]', frame=frame)
    for fc in _curves(root):
        for kp in fc.keyframe_points:
            if abs(kp.co.x - frame) < 1e-3:
                kp.interpolation = "BEZIER"


def _curves(root):
    from .keys import fcurves
    return [fc for fc in fcurves(root) if fc.data_path == '["show"]']
