"""Runs inside Blender, started by the `animatica` command:
    blender -b --factory-startup --python runner.py -- '<json options>'
Loads the user's script, picks the requested Scene classes, builds and renders them."""
import importlib.util
import inspect
import json
import os
import re
import sys
import traceback

opts = json.loads(sys.argv[sys.argv.index("--") + 1])


def _load_animatica(root):
    """Import the animatica package from root by its own folder only, so `from animatica import *`
    works. Putting root on the path would not do: after `pip install`, root is the user's
    site-packages, and Blender's Python would then pick up that Python's packages (numpy, ...)."""
    pkg = os.path.join(root, "animatica")
    spec = importlib.util.spec_from_file_location("animatica", os.path.join(pkg, "__init__.py"),
                                                  submodule_search_locations=[pkg])
    module = importlib.util.module_from_spec(spec)
    sys.modules["animatica"] = module
    spec.loader.exec_module(module)


_load_animatica(opts["package_root"])
script = os.path.abspath(opts["script"])


def project_root(start):
    """The nearest folder at or above start holding an animatica.toml (a project's root), or None."""
    d = start
    while True:
        if os.path.isfile(os.path.join(d, "animatica.toml")):
            return d
        up = os.path.dirname(d)
        if up == d:
            return None
        d = up


root = project_root(os.path.dirname(script))
if root:
    sys.path.insert(0, root)                               # so scripts can import the project's shared code
sys.path.insert(0, os.path.dirname(script))                # so scripts can import their own helpers (first)

from animatica import config, report  # noqa: E402
from animatica.scene import Scene  # noqa: E402

config.current["quality"] = opts["quality"]
config.current["fps"] = opts.get("fps")

spec = importlib.util.spec_from_file_location("animatica_user_script", script)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)

available = [c for c in vars(module).values()
             if inspect.isclass(c) and issubclass(c, Scene) and c is not Scene and c.__module__ == module.__name__]
names = [c.__name__ for c in available]
print("ANIMATICA_SCENES", ",".join(names), flush=True)

if opts["all"]:
    chosen = available
elif opts["scenes"]:
    missing = [n for n in opts["scenes"] if n not in names]
    if missing:
        print(f"ANIMATICA_ERROR scene(s) not found: {', '.join(missing)}. Available: {', '.join(names) or 'none'}")
        sys.exit(2)
    chosen = [c for n in opts["scenes"] for c in available if c.__name__ == n]
elif len(available) == 1:
    chosen = available
else:
    print(f"ANIMATICA_ERROR {len(available)} scenes in this file; name one (or use -a): {', '.join(names) or 'none'}")
    sys.exit(2)

media = os.path.join(os.path.dirname(script), "media")
# a numbered script (p01_map.py, 01_map.py) numbers its outputs: media/01_<Scene>/01_<Scene>_1080p24.mp4
m = re.match(r"[A-Za-z]?(\d+)_", os.path.basename(script))
number = m.group(1) if m else None
for cls in chosen:
    try:
        report.stage(f"Building {cls.__name__}")
        scene = cls().build()
        # the voice-over: --voice, else the scene's `voice` (a path relative to the script)
        voice = opts.get("voice") or getattr(cls, "voice", None)
        if voice and not os.path.isabs(voice):
            voice = os.path.normpath(os.path.join(os.path.dirname(script), voice))
        scene.output(media, last_frame=opts["last_frame"], at=opts["at"], video=not opts["blend_only"],
                     keep_frames=opts["keep_frames"], force=opts.get("force", False), number=number,
                     voice=voice)
    except Exception:
        traceback.print_exc()
        print(f"ANIMATICA_ERROR {cls.__name__} failed (see the traceback above)", flush=True)
        sys.exit(1)
