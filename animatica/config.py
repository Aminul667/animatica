"""Quality presets (Manim-style letters) and the active run settings."""

QUALITIES = {
    #     resolution     fps  EEVEE  Cycles  name used for the output file
    "l": ((854, 480), 15, 8, 16, "480p15"),
    "p": ((960, 540), 24, 8, 32, "540p24"),      # preview (default)
    "m": ((1280, 720), 30, 16, 64, "720p30"),
    "h": ((1920, 1080), 60, 64, 128, "1080p60"),
    "k": ((3840, 2160), 60, 64, 256, "2160p60"),
}

# set by the runner before a scene is built
current = {"quality": "p"}


def preset(q=None):
    res, fps, eevee, cycles, name = QUALITIES[q or current["quality"]]
    return {"resolution": res, "fps": fps, "eevee": eevee, "cycles": cycles, "name": name}
