"""`animatica join`: parts -> one video (runs in normal Python; Blender does the joining).

    animatica join p*.py -qh --fps 24                  the 1080p24 videos of these parts
    animatica join p*.py -qh --fps 24 -o section.mp4   ... into this file
    animatica join media/ -qh --fps 24                 every 1080p24 video in the folder
    animatica join a.mp4 b.mp4 -o both.mp4             these videos

Join only joins: it never renders. Render the parts first (animatica p01_x.py -qh --fps 24, ...).
A part script stands for its rendered video at the given quality (media/01_Scene/01_Scene_1080p24.mp4);
if that video is missing, join says which parts to render and stops. The parts play one after another
in the order given (a pattern like p*.py is sorted by name, so p01, p02, ... ), each with its own
sound. All must have the same size and frame rate.

The joined video goes into media/ (default name: the folder's name and the quality, e.g.
media/4.1_cubic_graphs_1080p24.mp4). Next to it, <name>.chapters.txt lists where each part starts,
ready for a YouTube description:
    0:00 What a cubic is
    0:34 The sign of a decides the ends
"""
import argparse
import ast
import glob
import json
import os
import re
import sys
import time

from . import config, system
from .progress import _fmt

JOINER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "joiner.py")


def _expand(items):
    """Arguments -> files: patterns are expanded here (Windows shells leave them alone)."""
    out = []
    for it in items:
        if any(c in it for c in "*?["):
            hits = sorted(glob.glob(it))
            if not hits:
                sys.exit(f"Nothing matches {it}")
            out += hits
        else:
            out.append(it)
    return out


def chapter_title(path):
    """A part's name for the chapter list: from a script's docstring ('..., part 2: The sign of a
    decides the ends. About ...'), else from the file name."""
    if path.endswith(".py"):
        try:
            with open(path, encoding="utf-8") as fh:
                doc = ast.get_docstring(ast.parse(fh.read())) or ""
            first = doc.strip().splitlines()[0] if doc.strip() else ""
            m = re.search(r"part\s+\d+\s*:\s*(.+?)\.(\s|$)", first, re.I) or re.search(r":\s*(.+?)\.(\s|$)", first)
            if m:
                return m.group(1).strip()
        except (OSError, SyntaxError):
            pass
    stem = os.path.splitext(os.path.basename(path))[0]
    stem = re.sub(r"_\d+p\d+$", "", stem)                         # drop _1080p24
    stem = re.sub(r"^[A-Za-z]?\d+_", "", stem)                    # drop p01_ / 01_
    words = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", stem).replace("_", " ")
    words = words.strip()
    return words[:1].upper() + words[1:]


def rendered_video(script, qname):
    """Where `animatica script.py` writes the script's video at this quality, or None when the script
    does not have exactly one scene: media/<NN_Scene>/<NN_Scene>_<quality>.mp4 next to the script
    (NN from a numbered file name, as the runner names it)."""
    try:
        with open(script, encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
    except (OSError, SyntaxError):
        return None
    scenes = [c.name for c in tree.body if isinstance(c, ast.ClassDef)
              and any(getattr(b, "id", getattr(b, "attr", None)) == "Scene" for b in c.bases)]
    if len(scenes) != 1:
        return None
    m = re.match(r"[A-Za-z]?(\d+)_", os.path.basename(script))
    name = scenes[0] if m is None else f"{m.group(1)}_{scenes[0]}"
    return os.path.join(os.path.dirname(os.path.abspath(script)), "media", name, f"{name}_{qname}.mp4")


def _clock(seconds):
    s = int(seconds)
    h, m, s = s // 3600, s % 3600 // 60, s % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def main(argv=None):
    p = argparse.ArgumentParser(prog="animatica join",
                                description="Join rendered parts into one video (it never renders).")
    p.add_argument("parts", nargs="+", help="part scripts (.py), part videos (.mp4) or folders of videos, in order")
    p.add_argument("-o", "--output", help="the joined video (default: media/<folder>_<quality>.mp4)")
    p.add_argument("-q", "--quality", choices=list("lpmhk"), default="p",
                   help="l=480p15  p=540p24 (default)  m=720p30  h=1080p60  k=2160p60")
    p.add_argument("--fps", type=int, help="frame rate instead of the quality's, e.g. -qh --fps 24")
    p.add_argument("-f", "--force", action="store_true", help="join again even if no part has changed")
    p.add_argument("-p", "--open", action="store_true", help="open the joined video when done")
    p.add_argument("--blender", help="path to blender.exe for this run")
    args = p.parse_args(argv)

    from .cli import find_blender, run_blender
    t0 = time.time()
    res, fps = config.QUALITIES[args.quality][0], args.fps or config.QUALITIES[args.quality][1]
    qname = f"{res[1]}p{fps}"
    items = _expand(args.parts)

    # 1. every part's rendered video
    parts, missing = [], []                          # (video, chapter title); scripts not rendered yet
    for item in items:
        if os.path.isdir(item):
            vids = sorted(v for v in glob.glob(os.path.join(item, "**", f"*_{qname}.mp4"), recursive=True)
                          if not os.path.isfile(os.path.splitext(v)[0] + ".join.json"))   # not joined ones
            if not vids:
                sys.exit(f"No {qname} videos in {item}")
            parts += [(v, chapter_title(v)) for v in vids]
        elif item.endswith(".py"):
            video = rendered_video(item, qname)
            if video is None or not os.path.isfile(video):
                missing.append(item)
            else:
                parts.append((video, chapter_title(item)))
        elif item.lower().endswith(".mp4"):
            if not os.path.isfile(item):
                sys.exit(f"Not found: {item}")
            parts.append((item, chapter_title(item)))
        else:
            sys.exit(f"Not a part: {item} (give .py scripts, .mp4 videos or folders)")
    if missing:
        sys.exit(f"Not rendered at {qname} yet, so nothing was joined:\n"
                 + "".join(f"    animatica {os.path.basename(m)} -q{args.quality}"
                           + (f" --fps {args.fps}" if args.fps else "") + "\n" for m in missing)
                 + "Render these, then join again.")
    if len(parts) < 2:
        sys.exit("Give at least two parts to join.")

    # 2. where the joined video goes
    if args.output:
        out = os.path.abspath(args.output)
    else:
        here = os.path.basename(os.path.abspath(os.getcwd()))
        out = os.path.abspath(os.path.join("media", f"{here}_{qname}.mp4"))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    stamp_file = os.path.splitext(out)[0] + ".join.json"
    stamp = [[os.path.abspath(v), os.path.getsize(v), os.path.getmtime(v)] for v, _ in parts]
    try:
        with open(stamp_file, encoding="utf-8") as fh:
            same = json.load(fh) == stamp
    except (OSError, ValueError):
        same = False
    chapters_file = os.path.splitext(out)[0] + ".chapters.txt"
    if same and os.path.isfile(out) and not args.force:
        print(f"\nJoin: the parts have not changed since {os.path.basename(out)} was made, skipped (-f joins anyway)")
    else:
        # 3. Blender puts them end to end, with their sound
        blender = find_blender(args.blender)
        if not blender:
            sys.exit("Blender not found. Use animatica --set-blender \"C:/path/to/blender.exe\".")
        print(f"\nJoining {len(parts)} parts")
        opts = {"package_root": os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                "videos": [os.path.abspath(v) for v, _ in parts], "output": out}
        code, _, _, log, show = run_blender(blender, JOINER, opts)
        if code != 0:
            sys.exit(code)
        show.done()
        lengths = json.loads(next(ln for ln in log if ln.startswith("ANIMATICA_JOINED "))[len("ANIMATICA_JOINED "):])
        start, lines = 0.0, []
        for (v, title), sec in zip(parts, lengths):
            lines.append(f"{_clock(start)} {title}")
            start += sec
        with open(chapters_file, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
        with open(stamp_file, "w", encoding="utf-8") as fh:
            json.dump(stamp, fh)
        print(f"\nChapters ({_clock(start)} in all):")
        print("\n".join("  " + ln for ln in lines))
    print(f"\nvideo: {out}\nchapters: {chapters_file}\nDone in {_fmt(time.time() - t0)}")
    if args.open:
        system.open_file(out)


if __name__ == "__main__":
    main()
