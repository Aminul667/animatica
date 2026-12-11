"""Render settings and output: stills and MP4 (via Blender's sequencer, no ffmpeg needed)."""
import glob
import os
import shutil
import tempfile

import bpy

from . import report


def enable_gpu():
    """The Cycles device is a Blender *preference* (not saved in .blend files),
    so it has to be switched on in every command-line render."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.refresh_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            return kind
    return None


def configure(scene, engine, q):
    """q: a quality preset from config.preset()."""
    scene.render.resolution_x, scene.render.resolution_y = q["resolution"]
    scene.render.resolution_percentage = 100
    scene.render.fps = q["fps"]
    if engine.upper() == "CYCLES":
        scene.render.engine = "CYCLES"
        if enable_gpu():
            scene.cycles.device = "GPU"
        scene.cycles.samples = q["cycles"]
        scene.cycles.use_denoising = True
    else:
        for name in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
            try:
                scene.render.engine = name
                break
            except TypeError:
                pass
        scene.eevee.taa_render_samples = q["eevee"]


class _handler:
    """Attach a render handler for the duration of a `with` block."""
    def __init__(self, kind, fn):
        self.list, self.fn = getattr(bpy.app.handlers, kind), fn

    def __enter__(self):
        self.list.append(self.fn)

    def __exit__(self, *exc):
        if self.fn in self.list:
            self.list.remove(self.fn)


def still_path(out_dir, frame, fps):
    return os.path.join(out_dir, f"t{(frame - 1) / fps:05.2f}s.png")


def stills(scene, frames, out_dir, fps):
    """PNGs named by time, e.g. stills/t03.00s.png."""
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    for f in frames:
        scene.frame_set(f)
        scene.frame_set(f)       # again: drivers (text sizes) read values keyed on this frame
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = still_path(out_dir, f, fps)
        report.stage(f"Rendering still t={(f - 1) / fps:.2f}s")
        with _handler("render_stats", report.samples_handler):
            bpy.ops.render.render(write_still=True)
        paths.append(scene.render.filepath)
    return paths


def video(scene, mp4, keep_frames=False, voice=None):
    """Render frames to a temporary folder, join them into mp4, then delete the frames
    (unless keep_frames, in which case they stay in <video>_frames next to the mp4).
    voice: an audio file laid under the video from its first frame (AAC in the mp4). It is cut
    off at the video's end; a note says so when it is longer."""
    if keep_frames:
        frames_dir = os.path.splitext(mp4)[0] + "_frames"
        os.makedirs(frames_dir, exist_ok=True)
        for old in glob.glob(os.path.join(frames_dir, "f_*.png")):
            os.remove(old)
    else:
        frames_dir = tempfile.mkdtemp(prefix="animatica_frames_")
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.join(frames_dir, "f_")
    total = scene.frame_end - scene.frame_start + 1
    done = [0]

    def frame_written(*_):
        done[0] += 1
        report.progress(done[0], total, "frames", every=0)

    report.stage("Rendering video")
    with _handler("render_write", frame_written):
        bpy.ops.render.render(animation=True)
    files = sorted(glob.glob(os.path.join(frames_dir, "f_*.png")))

    st = bpy.data.scenes.new("animatica_stitch")
    st.render.fps = scene.render.fps
    st.render.resolution_x = scene.render.resolution_x
    st.render.resolution_y = scene.render.resolution_y
    st.view_settings.view_transform = "Standard"
    se = st.sequence_editor_create()
    strips = se.strips if hasattr(se, "strips") else se.sequences
    strip = strips.new_image("frames", files[0], channel=1, frame_start=1)
    for p in files[1:]:
        strip.elements.append(os.path.basename(p))
    st.frame_start, st.frame_end = 1, len(files)
    if voice:
        sound = strips.new_sound("voice", voice, channel=2, frame_start=1)
        spare = (len(files) - sound.frame_final_duration) / st.render.fps
        if spare < 0:
            print(f"ANIMATICA_NOTE the voice-over is {-spare:.2f}s longer than the video; its end is cut off",
                  flush=True)
        else:
            print(f"ANIMATICA_NOTE voice-over ends {spare:.2f}s before the video", flush=True)
    img = st.render.image_settings
    if hasattr(img, "media_type"):
        img.media_type = "VIDEO"
    img.file_format = "FFMPEG"
    st.render.ffmpeg.format = "MPEG4"
    st.render.ffmpeg.codec = "H264"
    st.render.ffmpeg.constant_rate_factor = "HIGH"
    if voice:
        st.render.ffmpeg.audio_codec = "AAC"
        st.render.ffmpeg.audio_bitrate = 192
        st.render.ffmpeg.audio_mixrate = 48000
    st.render.use_sequencer = True
    st.render.use_file_extension = False
    st.render.filepath = mp4
    report.stage("Joining frames into MP4")
    bpy.ops.render.render(animation=True, scene=st.name)
    bpy.data.scenes.remove(st)
    if not keep_frames:
        shutil.rmtree(frames_dir, ignore_errors=True)
    return mp4
