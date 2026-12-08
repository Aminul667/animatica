"""Runs inside Blender, started by the `animatica` command:
    blender -b --factory-startup --python runner.py -- '<json options>'
Loads the user's script, picks the requested Scene classes, builds and renders them."""
import importlib.util
import inspect
import json
import os
import sys
import traceback

opts = json.loads(sys.argv[sys.argv.index("--") + 1])
sys.path.insert(0, opts["package_root"])                   # so `from animatica import *` works
script = os.path.abspath(opts["script"])
sys.path.insert(0, os.path.dirname(script))                # so scripts can import their own helpers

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
for cls in chosen:
    try:
        report.stage(f"Building {cls.__name__}")
        scene = cls().build()
        scene.output(media, last_frame=opts["last_frame"], at=opts["at"], video=not opts["blend_only"],
                     keep_frames=opts["keep_frames"], force=opts.get("force", False))
    except Exception:
        traceback.print_exc()
        print(f"ANIMATICA_ERROR {cls.__name__} failed (see the traceback above)", flush=True)
        sys.exit(1)
