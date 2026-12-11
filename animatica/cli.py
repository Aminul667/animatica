"""The `animatica` command (runs in normal Python; starts Blender in the background).

    animatica scene.py MyScene            preview quality (540p, 24 fps)
    animatica scene.py MyScene -ql        480p15   | -qm 720p30 | -qh 1080p60 | -qk 2160p60
    animatica scene.py MyScene -s         still of the last frame
    animatica scene.py MyScene --at 2,4.5 stills at those times (seconds)
    animatica scene.py MyScene -p         open the result when finished
    animatica scene.py -a                 every scene in the file
    animatica scene.py MyScene --blend    only build media/MyScene/MyScene.blend (numbered script p01_x.py: media/01_MyScene/)
    animatica scene.py MyScene --voice take.mp3   with this voice-over (default: the scene's `voice`)
    animatica --set-blender "C:/.../blender.exe"   remember which Blender to use
    animatica timings voice.mp3           when each word is spoken (optional, needs faster-whisper)
    animatica join p*.py -qh --fps 24     render the parts (if needed) and join them into one video
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

from . import system
from .progress import Display, _fmt

PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runner.py")
CONFIG = system.config_path()


def _load_config():
    try:
        with open(CONFIG, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def _version_key(path):
    return [int(n) for n in re.findall(r"\d+", os.path.basename(os.path.dirname(path)))]


def find_blender(explicit=None):
    candidates = [explicit, os.environ.get("ANIMATICA_BLENDER"), _load_config().get("blender")]
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    found = system.blender_candidates()
    return sorted(found, key=_version_key)[-1] if found else None      # newest installed version


def run_blender(blender, script, opts, show=None):
    """Run a Blender-side script in the background and draw its progress messages.
    Returns (exit code, results, results to show, log lines, display). A failure is explained
    on screen, with Blender's last lines unless it was a usage error (exit code 2)."""
    cmd = [blender, "-b", "--factory-startup", "--python", script, "--", json.dumps(opts)]
    results, results_shown, log = [], [], []
    show = show or Display()
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    show.stage("Starting Blender")
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, env=env)
    try:
        for line in proc.stdout:
            line = line.rstrip()
            log.append(line)
            if line.startswith("ANIMATICA_STAGE "):
                show.stage(line[len("ANIMATICA_STAGE "):])
            elif line.startswith("ANIMATICA_PROGRESS "):
                done, total, unit = line.split()[1:4]
                show.progress(int(done), int(total), unit)
            elif line.startswith("ANIMATICA built"):
                show.line("  " + line[len("ANIMATICA built "):])
            elif line.startswith("ANIMATICA_NOTE "):
                show.line("  " + line[len("ANIMATICA_NOTE "):])
            elif line.startswith("ANIMATICA_SKIP "):
                kind = line.split(" ", 2)[1]
                show.line(f"  {kind}: unchanged since its last render, skipped (-f renders anyway)")
            elif line.startswith("ANIMATICA_RESULT"):
                kind, path = line.split(" ", 2)[1:]
                results.append((kind, path))
                if kind != "blend":
                    results_shown.append((kind, path))
            elif line.startswith("ANIMATICA_ERROR"):
                show.fail()
                print("ERROR:", line[len("ANIMATICA_ERROR "):])
    except KeyboardInterrupt:
        proc.kill()
        show.fail()
        sys.exit("Stopped.")
    code = proc.wait()
    if code != 0:
        show.fail()
        if code != 2:                                   # 2 = a usage error already explained above
            tail = [ln for ln in log if ln.strip() and not ln.startswith("ANIMATICA")][-25:]
            print("\n--- Blender output (last lines) ---\n" + "\n".join(tail))
    return code, results, results_shown, log, show


def main(argv=None):
    """The `animatica` command. Returns nothing: the console launcher would take a value as an error."""
    render(argv)


def render(argv=None):
    """The command's work; returns the (kind, path) results shown, for `animatica join`."""
    argv = sys.argv[1:] if argv is None else list(argv)
    if argv[:1] == ["timings"]:                     # the optional voice-over timings command
        from .timings import main as timings
        return timings(argv[1:])
    if argv[:1] == ["join"]:                        # parts -> one video
        from .join import main as join
        return join(argv[1:])
    p = argparse.ArgumentParser(prog="animatica", description="Render Animatica scenes with Blender.")
    p.add_argument("file", nargs="?", help="the scene script (.py)")
    p.add_argument("scenes", nargs="*", help="scene class name(s); optional if the file has one scene")
    p.add_argument("-q", "--quality", choices=list("lpmhk"), default="p",
                   help="l=480p15  p=540p24 (default)  m=720p30  h=1080p60  k=2160p60")
    p.add_argument("-s", "--last-frame", action="store_true", help="render only the last frame as a PNG")
    p.add_argument("--fps", type=int, help="frame rate instead of the quality's, e.g. -qh --fps 24 = 1080p24")
    p.add_argument("--at", help="render stills at these times in seconds, e.g. 1.5,4")
    p.add_argument("-p", "--open", action="store_true", help="open the result when done")
    p.add_argument("-a", "--all", action="store_true", help="render every scene in the file")
    p.add_argument("--blend", action="store_true", help="only build the .blend file, no rendering")
    p.add_argument("--voice", metavar="AUDIO", help="voice-over for the video (overrides the scene's `voice`)")
    p.add_argument("--keep-frames", action="store_true", help="keep the PNG frames of a video")
    p.add_argument("-f", "--force", action="store_true", help="render even if nothing changed since the last render")
    p.add_argument("--blender", help="path to blender.exe for this run")
    p.add_argument("--set-blender", metavar="PATH", help="remember this blender.exe for future runs")
    args = p.parse_args(argv)

    if args.set_blender:
        if not os.path.isfile(args.set_blender):
            sys.exit(f"Not a file: {args.set_blender}")
        os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
        cfg = _load_config()
        cfg["blender"] = os.path.abspath(args.set_blender)
        with open(CONFIG, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, indent=2)
        print(f"Saved: {cfg['blender']}")
        if not args.file:
            return
    if not args.file:
        p.print_help()
        return
    if not os.path.isfile(args.file):
        sys.exit(f"Script not found: {args.file}")
    blender = find_blender(args.blender)
    if not blender:
        sys.exit("Blender not found. Use --set-blender \"C:/path/to/blender.exe\".")

    opts = {
        "package_root": PACKAGE_ROOT,
        "script": os.path.abspath(args.file),
        "scenes": args.scenes,
        "all": args.all,
        "quality": args.quality,
        "fps": args.fps,
        "last_frame": args.last_frame,
        "at": [float(t) for t in args.at.split(",")] if args.at else [],
        "blend_only": args.blend,
        "keep_frames": args.keep_frames,
        "force": args.force,
        "voice": os.path.abspath(args.voice) if args.voice else None,
    }
    code, results, results_shown, _, show = run_blender(blender, RUNNER, opts)
    if code == 0:
        show.done()
        for kind, path in results_shown:
            print(f"{kind}: {path}")
        print(f"Done in {_fmt(time.time() - show.t_start)}")
    else:
        sys.exit(code)
    if args.open and results:
        target = [r for r in results if r[0] != "blend"] or results
        system.open_file(target[-1][1])
    return results_shown


if __name__ == "__main__":
    main()
