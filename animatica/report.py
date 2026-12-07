"""Progress messages from inside Blender to the `animatica` command (which draws them).
Plain flushed prints, so they also make sense in Blender's own console."""
import re
import time

_last = [0.0]


def stage(label):
    print(f"ANIMATICA_STAGE {label}", flush=True)


def progress(done, total, unit, every=0.1):
    """Throttled: at most one message per `every` seconds (always the final one)."""
    now = time.time()
    if done >= total or now - _last[0] >= every:
        _last[0] = now
        print(f"ANIMATICA_PROGRESS {done} {total} {unit}", flush=True)


_SAMPLES = re.compile(r"(\d+)\s*/\s*(\d+)\s*samples", re.I)


def samples_handler(stats):
    """bpy.app.handlers.render_stats callback: forwards 'Rendering 12 / 64 samples'."""
    m = _SAMPLES.search(stats)
    if m:
        progress(int(m.group(1)), int(m.group(2)), "samples")
