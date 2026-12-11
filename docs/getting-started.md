# Getting started

This page takes you from an empty file to a rendered video. It assumes animatica, Blender and LaTeX
are installed ([installation.md](installation.md)).

## A first scene

Save this as `first.py`:

```python
from animatica import *


class FirstGraph(Scene):
    def construct(self):
        ax = Axes(x_range=(-3, 3, 1), y_range=(-2, 2, 1), numbers=True, labels=("x", "y"))
        self.camera.frame(ax, margin=0.12)                 # aim the camera so the axes fill the picture
        curve = ax.plot(lambda x: x**3 / 4 - x)
        title = Tex(r"y = \tfrac14 x^3 - x", height=0.5).move_to(ax.c2p(-1.8, 1.6))

        self.play(Create(ax), duration=1.5)                # the axes draw themselves
        self.play(Create(curve), duration=2)               # then the curve traces in
        self.play(Write(title), duration=1.2)
        self.wait(1)
```

A scene is a class with a `construct` method. Inside it you make things (`Axes`, `Tex`, `ax.plot`,
...) and animate them with `self.play(...)`.

## Render it

```
animatica first.py -s          # a still of the last frame: fast, to check the picture
animatica first.py -p          # the video at preview quality (540p, 24 fps), opened when done
animatica first.py -qh -p      # 1080p
```

Results go into `media/` next to the script:

```
media/FirstGraph/FirstGraph.blend          the Blender file (open it to scrub or edit by hand)
media/FirstGraph/FirstGraph_540p24.mp4     the video
media/FirstGraph/stills/t05.71s.png        stills, named by their time
```

A scene that has not changed since its last render is not rendered again; `-f` forces it.

**Tip.** Check a scene with stills at the moments that matter (`--at 1.5,3,4.7`) and render the video
once those look right: a still takes seconds, a video minutes.

## Time

Every time is in seconds from the start of the scene. `play` runs one after another by default; `at=`
places an animation at an exact time instead, which is what you want when it has to match a
voice-over:

```python
self.play(Create(ax), duration=1.5)                 # 0 to 1.5 s
self.play(Create(curve), duration=2)                # 1.5 to 3.5 s: after the one before
self.play(Write(title), duration=1.2, at=2.0)       # 2.0 to 3.2 s: overlaps the curve
self.play(Create(a), Create(b), duration=1)         # several animations in one play run together
self.wait(1)                                        # the scene's end: one second after the last
```

The scene lasts until its last animation (plus any `wait`).

## Several scenes, numbered parts

A file can hold several scenes; name the one to render (`animatica file.py MyScene`) or render them
all (`-a`). For a video in parts, number the files: `p01_intro.py`, `p02_rules.py`, ... Their outputs
are numbered too (`media/01_Intro/01_Intro_1080p24.mp4`), so they sort in order. `animatica join
p*.py -qh --fps 24` renders them (where needed) and joins them into one video with a chapter list
([cli.md](cli.md#animatica-join)).

## A project with shared code

A course or series usually shares a look, colours and helpers. Put an empty `animatica.toml` in the
project's top folder: every scene below it can then import from that folder.

```
my_course/
  animatica.toml
  common/style.py            # colours, fonts, helpers
  chapter01/p01_intro.py     # from common.style import *
```

See `examples/project/`.

## The look

The default theme is dark with softly glowing graphs. Change it at the top of a file (or in your
project's shared style), and every object follows:

```python
DEFAULT.update(bloom=0, vignette=1)                  # no glow
DEFAULT.update(font="sans", graph_font="libertine")  # sans-serif text, Libertine on graphs
```

[features.md](features.md#the-look) lists the colours and theme settings.

## Next

- [features.md](features.md): everything animatica can draw and animate, with code.
- [voice-over.md](voice-over.md): put a recording under the video and time the animation to it.
- [cli.md](cli.md): every option of the `animatica` command.
- `examples/`: small scenes, one per feature.
