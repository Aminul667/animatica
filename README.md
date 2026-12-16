# Animatica

Scripted maths and explainer videos in Blender. Describe a scene in Python (axes, curves, equations,
shapes, a camera) and how it animates; `animatica` builds it in Blender and renders an MP4.

```python
from animatica import *


class FirstGraph(Scene):
    def construct(self):
        ax = Axes(x_range=(-3, 3, 1), y_range=(-2, 2, 1), numbers=True, labels=("x", "y"))
        self.camera.frame(ax, margin=0.12)
        curve = ax.plot(lambda x: x**3 / 4 - x)
        self.play(Create(ax), duration=1.5)                 # the axes draw themselves
        self.play(Create(curve), duration=2)                # the curve traces in
        self.play(Write(Tex(r"y = \tfrac14 x^3 - x", height=0.5).move_to(ax.c2p(-1.8, 1.6))), at=3.0)
```

```
animatica first.py -s          a still of the last frame
animatica first.py -p          the video (540p), opened when done
animatica first.py -qh -p      1080p
```

- 2D and 3D: axes, graphs, areas, vectors, surfaces, a camera that frames and orbits.
- Equations in LaTeX that write themselves, morph into each other and point at their terms.
- Flat graphics for explainer scenes: icons, cards, maps, paths.
- A timeline in seconds, with exact timestamps for syncing to a voice-over.
- A voice-over under the video, and optional word timings to time the animation to it.
- Parts of a long video joined into one, with a YouTube chapter list (`animatica join`).
- Everything is ordinary Blender keyframes: open the `.blend` and edit by hand.

## Install

animatica needs **Python 3.10+**, **Blender 5.x** and a **LaTeX distribution** (MiKTeX or TeX Live)
with `dvisvgm`. Windows for now; Mac and Linux are planned.

```
pip install animatica                  # the package and the `animatica` command
pip install "animatica[timings]"       # with the optional voice-over timings
pip install -e path/to/animatica       # or from a copy of the repository, to work on it
```

Step by step, with checks and troubleshooting: [docs/installation.md](https://github.com/Aminul667/animatica/blob/main/docs/installation.md).

## Documentation

| Page | For |
|---|---|
| [Installation](https://github.com/Aminul667/animatica/blob/main/docs/installation.md) | Python, Blender, LaTeX, the optional extras |
| [Getting started](https://github.com/Aminul667/animatica/blob/main/docs/getting-started.md) | a first scene, rendering, time, projects |
| [Features](https://github.com/Aminul667/animatica/blob/main/docs/features.md) | everything it can draw and animate, with code; the look; the modules |
| [Voice-over](https://github.com/Aminul667/animatica/blob/main/docs/voice-over.md) | a recording under the video; timing the animation to it |
| [Command line](https://github.com/Aminul667/animatica/blob/main/docs/cli.md) | every option of `animatica`, `animatica timings` and `animatica join` |

[`examples/`](https://github.com/Aminul667/animatica/tree/main/examples) holds a small scene for each feature.

## Conventions

- World Z is up. 2D content lives in the XZ plane; the default camera looks along +Y at it.
- Everything animated is ordinary keyframes: open `media/<Scene>/<Scene>.blend` and scrub or edit by hand.
- Visual tests: `examples/` (render with `animatica <file> -a -s` after changes and compare).

## Licence

MIT: see [LICENSE](https://github.com/Aminul667/animatica/blob/main/LICENSE).
