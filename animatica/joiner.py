"""Blender-side half of `animatica join`: puts part videos end to end, with their sound, in Blender's
video editor and encodes one MP4 (H.264 + AAC, with Blender's built-in FFmpeg)."""
import json
import os
import sys

import bpy

opts = json.loads(sys.argv[sys.argv.index("--") + 1])
sys.path.insert(0, opts["package_root"])
from animatica import report  # noqa: E402

videos, out = opts["videos"], opts["output"]
sc = bpy.context.scene
se = sc.sequence_editor_create()
strips = se.strips if hasattr(se, "strips") else se.sequences


def probe(path):
    """(width, height, fps) of a video."""
    m = strips.new_movie("probe", path, channel=1, frame_start=1)
    el = m.elements[0]
    info = (el.orig_width, el.orig_height, round(m.fps, 3))
    strips.remove(m)
    return info


report.stage("Reading the parts")
w, h, fps = probe(videos[0])
for v in videos[1:]:
    if probe(v) != (w, h, fps):
        ww, hh, ff = probe(v)
        print(f"ANIMATICA_ERROR {os.path.basename(v)} is {ww}x{hh} at {ff:g} fps, the first part "
              f"{w}x{h} at {fps:g} fps: render every part at the same quality", flush=True)
        sys.exit(2)
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
sc.render.fps, sc.render.fps_base = round(fps), round(fps) / fps

frame, lengths = 1, []
for i, v in enumerate(videos):
    m = strips.new_movie(f"part{i + 1}", v, channel=1, frame_start=frame)
    try:
        strips.new_sound(f"sound{i + 1}", v, channel=2, frame_start=frame)
    except (RuntimeError, TypeError):
        pass                                                  # a silent part
    n = m.frame_final_duration
    lengths.append(n / fps)
    frame += n
sc.frame_start, sc.frame_end = 1, frame - 1

sc.view_settings.view_transform = "Standard"                  # the parts' colours, unchanged
img = sc.render.image_settings
if hasattr(img, "media_type"):
    img.media_type = "VIDEO"
img.file_format = "FFMPEG"
ff = sc.render.ffmpeg
ff.format, ff.codec, ff.constant_rate_factor = "MPEG4", "H264", "HIGH"
ff.audio_codec, ff.audio_bitrate, ff.audio_mixrate = "AAC", 192, 48000
sc.render.use_sequencer = True
sc.render.use_file_extension = False
sc.render.filepath = out

total = sc.frame_end
done = [0]


def written(*_):
    done[0] += 1
    report.progress(done[0], total, "frames")


report.stage(f"Joining {len(videos)} parts into one MP4")
bpy.app.handlers.render_write.append(written)
bpy.ops.render.render(animation=True)
print("ANIMATICA_JOINED " + json.dumps(lengths), flush=True)
