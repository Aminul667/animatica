# Animatica

Reusable building blocks for scripted Blender videos (Blender 5.3, Python). Grows as videos need it:
anything needed by a second video moves in here.

## Use in a video

```python
from animatica import *

class MyVideo(Scene):
    def construct(self):
        self.camera.flat(center=(2, 1), width=10)          # 2D view   (or self.camera.orbit(...) for 3D)
        ax = Axes(x_range=(-1, 5, 1), y_range=(-1, 3, 1), numbers=True, labels=("x", "y"),
                  grid=True, colors=("#E57373", "#81C784"))
        self.play(Create(ax), duration=2)                  # sequential timing...
        self.play(FadeOut(ax), at=6.0)                     # ...or an exact timestamp (seconds)
        self.mark("end")                                   # marker on Blender's timeline
```

Graphs trace themselves in, stay inside the axis ranges and break at jumps (tan x):

```python
g = ax.plot(math.sin)                                      # y = f(x); colours come from the palette
h = ax.plot_parametric(lambda t: (cos(t), sin(t), t / 5), t_range=(0, 12))   # (x, y) or (x, y, z)
self.play(Create(g), duration=2)
```

Points, vectors and guide lines (2D and 3D; colours continue the palette after the curves):

```python
p = ax.dot(3, 2, label=r"P(3,\,2)")          # pops in; direction="ur"/"u"/"r"/... places the label
g = ax.guides(3, 2)                           # dashed lines to the axes (3D: via the floor)
v = ax.vector(1, 3, label=r"\vec v")          # arrow from the origin (start= for another tail)
self.play(Create(p), Create(g), Create(v))
```

Areas, Riemann rectangles and polygons (2D axes):

```python
area = ax.area(lambda x: x**2, 0, 1)                       # shaded region; Create rises it from the axis
r = ax.riemann(lambda x: x**2, 0, 1, n=2)                  # rectangles (side="right"/"left"/"mid"); r.total
self.play(Create(r))                                       # they grow up from the axis, left to right
finer = ax.riemann(lambda x: x**2, 0, 1, n=10)
self.play(Refine(r, finer))                                # each rectangle splits, the tops settle
tri = ax.polygon([(-1, 1), (1, 1), (0, 0)], color=DEFAULT["highlight"])   # Create unfolds it from its first edge
```

Colour part of an equation with the theme's named colours (`red`, `blue`, `gold`, `purple`,
`green`, `white`, `highlight`): `Tex(r"\int_0^1 x^2\,dx = \color{highlight}{?}")`.

Surfaces (ThreeDAxes): a translucent skin with mesh lines that rises out of the floor:

```python
s = ax.surface(lambda x, y: math.sin(x) * math.cos(y))     # opacity=, wire=, wire_every=, resolution=
self.play(Create(s), duration=3)
```

Equations write themselves in and morph into each other (`Tex(height=)` is the font size, so
equations of the same height have the same letter size):

```python
eq1 = Tex(r"(a+b)^2", height=0.7)
self.play(Write(eq1), duration=1.5)                         # a pen traces each symbol, then it fills in
# Write(eq1, lag=0.25, pen=2.5)  lag: overlap between symbols, pen: brightness of the tracing stroke
# LightUp(eq1)                    alternative: symbols flash in and rise, left to right
eq2 = Tex(r"a^2 + 2ab + b^2", height=0.7).move_to(eq1.root.location)
self.play(Transform(eq1, eq2), duration=1.6)               # shared symbols glide (along arcs) to their places
# matching: whole words first (x^2, 2ab), then single symbols by least travel; exponents stay exponents
```

Pointing at a term: name it in LaTeX with `eq.part(...)` (`occurrence=1` for the second one).
Marks attach to the equation and follow it; the colour is the theme highlight unless given.

```python
eq = Tex(r"\int_0^1 x^2\,dx = ?", height=0.9)
self.play(Create(Box(eq.part("?"))))                         # a rounded box draws itself around it
self.play(Create(Underline(eq.part("x^2"))))                 # a line draws under it, left to right
self.play(Create(Note(eq.part("x^2"), "the height of each strip", direction="d")))   # arrow, then note
self.play(Indicate(eq.part("?")))                            # swells and flashes, then settles
self.play(FadeTo(v, 0.2)); self.play(FadeTo(v, 1))          # dim something, bring it back (examples/fade_to.py)
self.play(Tug(point, toward=(0.3, 0, 0.2)))                 # pulled, springs back: anchored (examples/free_vector.py)
```

Lines, arrows, arcs and angles: each draws itself as one stroke (`Create`).

```python
A, B, C = Dot(pa, label="A"), Dot(pb, label="B"), Dot(pc, label="C")
ab = Line(A, B)                                   # ends can be points or Dots; lines stay on moving Dots
Arrow(p, q, tips="both")                          # double arrow; bend=50 for a curved one (+ bulges left)
Arc(centre, 1.5, start=0, angle=120)              # counterclockwise from 0 degrees = right; tips= too
Circle(centre, 1.5)
Angle(C, A, B)                                    # the angle at A: an arc, or a small square at 90 degrees
Angle(A, B, C, label=r"\theta")
self.play(MoveTo(C, (-1.2, 0, 1.9)))              # the lines ending on C follow it
```
Only plain straight lines follow moving dots; arrows, bent lines and angle marks keep their shape.

Vectors (`ax.vector` gives one too; `Vector(end, start=...)` works without axes):

```python
u = ax.vector(4, 1, label=r"\vec u")
v = ax.vector(1, 3, label=r"\vec v", direction="r")
self.play(Create(u.components(labels=("4", "1"))))     # component arrows along x, then y (arrows=False: dashed)
self.play(HeadToTail(v, u))                            # v slides to start at u's tip
self.play(Create(u.plus(v, label=r"\vec u + \vec v")))  # the sum, in the highlight colour
```

Linear maps: a plane of grid lines that a matrix moves, with vectors, dots and graphs carried along.

```python
ax = Axes(x_range=(-6, 6, 1), y_range=(-4, 4, 1), x_length=12, y_length=8, grid=True, tips=False)
plane = ax.plane()                  # every line keeps the colour of where it started: red -> gold -> blue
i = ax.vector(1, 0, color=DEFAULT["green"], label=r"\hat\imath")      # basis colours outside the gradient
m = MatrixTex([[1, 1], [0, 1]], colors=("green", "purple")).move_to((7.6, 0, 2.6))   # columns = basis colours
self.play(FadeIn(m))
self.play(ApplyMatrix([[1, 1], [0, 1]], plane, i, p), duration=2.5)   # matrices stack: B @ A
```
`ax.plane(colors=(...), dim=, step=, extent=)` changes the gradient, brightness, spacing and reach.
In between, points move straight from the old image to the new one ((1-t)A + tB); lines keep their
thickness (shape keys), and arrow tips and labels ride on the tips (labels stay on their side).
3x3 matrices work on `ThreeDAxes` vectors and dots (see `examples/space_3d.py`).

Flat graphics for story and explainer scenes (maps, diagrams): no glow, rounded corners, depth layers.

```python
home = icon("home").move_to((-4, -0.3, -3.5))           # round badge + glyph: "home", "store"
self.play(PopIn(home), duration=0.6)                    # grows a little past full size, then settles
pin = Pin(color="red").move_to((4, -0.35, 3.1))         # its point is at its position
self.play(Drop(pin), duration=0.65)                     # falls in and bounces
self.play(Create(Pulse((4, -0.28, 2.5), 0.65)))         # rings spread out once and fade
card = Card("Distance", "5 km").move_to((-1, -0.4, 1))  # title + value, sized to the text
auto = car(); auto.rotate(-37, "Y")                     # top-down car with soft headlights
arrow = Arrow(a, b, color="#2BD4EE", glow=1.0).add_halo()  # soft glow = a wider see-through copy
Wedge(home_point, 2.75, 0, 37, "gold", opacity=0.16)    # the filled inside of an angle
Reshape(street, centre=(3, 0), size=(0.012, 9), color="#FFFFFF", glow=0.22)  # stretch/move/recolour into a rectangle
g = Gauge(max=120, unit="km/h"); self.play(GaugeTo(g, 60))  # speedometer: needle and readout in step
Compass(radius=1.6)                                     # N, E, S, W ring (examples/dashboard.py)
icon("mailbox"); person(size=0.6)                       # map badge; a small 2D person, feet at its position
icon("worker"); crate(1.1)                             # a worker in a hard hat; a wooden crate seen from above
route = Path([p0, p1, p2, p3], color="#8FA0B4", stroke=0.025)   # a smooth winding path
self.play(Walk(person, route, bob=0.03))                 # walks it at an even pace, drawing it in step
d = LiveArrow(color="#2BD4EE")                           # an arrow whose ends follow moving things
self.play(Track(d, start, person, readout=Coords(column=True)))  # with a live [x y] (examples/walk.py)
```
Shapes stack by depth (y): smaller is nearer the camera. `examples/graphics_demo.py` shows them together, `examples/map_to_grid.py` turns map streets into a grid; the full map scene lives in the Linear Algebra project.

Numbers that change, and number lines:

```python
line = NumberLine((0, 4, 1), length=8, number_size=0.32)     # every step ticked and numbered, 0 too
d = line.dot(0)
label = Tex(r"x =", height=0.8)
x = Number(0, decimals=2, height=0.8).next_to(label)          # fixed-width digits, so they don't jitter
self.play(MoveTo(d, line.n2p(3.5)), Count(x, 3.5), duration=2.5)   # same easing: the reading follows the point
```

3D: the camera frames things for you and moves along arcs.

```python
ax = ThreeDAxes(x_range=(0, 4, 1), y_range=(0, 4, 1), z_range=(0, 3, 1), numbers=True, labels=("x", "y", "z"))
self.camera.frame(ax, theta=-60, phi=65)                   # aim + zoom to fit (orbit(...) to place by hand)
self.play(Create(ax), duration=2)
self.play(OrbitCamera(90, frame=[ax]), duration=4)        # turn around the target, staying in frame
self.play(MoveCamera(phi=40), duration=2)                  # any of theta, phi, distance, target, lens, width
self.play(OrbitCamera(360, ease="linear"), duration=20, background=True)   # runs under later animations
self.play(MoveCamera(phi=45), duration=3)                  # ...and combines with them: rises while spinning
```

3D numbers and labels face the camera and keep one size on screen, near or far. Where the camera's
path would make them overlap on screen, the less important one shrinks away until the overlap is
over (axis labels > point labels > numbers; between equals the nearer one stays).

Camera moves combine: each changes only the settings it names, orbits add up, and a later move on
the same setting takes over from wherever the camera is at that moment.

A file can hold several scenes. Render with the `animatica` command (installed with `pip install -e .`):

```
animatica my_video.py MyVideo          preview, 540p24 (default)
animatica my_video.py MyVideo -ql      480p15   (-qm 720p30, -qh 1080p60, -qk 2160p60)
animatica my_video.py MyVideo -s       last frame as a PNG
animatica my_video.py MyVideo --at 2,4 stills at 2 s and 4 s
animatica my_video.py MyVideo -qh --fps 24   1080p at 24 fps (any quality, another frame rate)
animatica my_video.py MyVideo -p       open the result when done
animatica my_video.py -a               every scene in the file
animatica my_video.py MyVideo --blend  only build the .blend
animatica my_video.py MyVideo -f       render even if nothing changed
animatica --set-blender "C:/.../blender.exe"   choose the Blender (else the newest installed is used)
```

While it runs, the terminal shows each stage (starting Blender, building, saving, rendering, joining
the MP4) with a clock, and a progress bar with ETA for samples (stills) and frames (videos).

Unchanged scenes are not rendered again: after building, the scene's fingerprint (objects, keyframes,
geometry, materials, camera, render settings) is compared with the one that made the existing file
(`media/<Scene>/.animatica_cache.json`). Any change, even one colour digit, renders again.

Output: `media/<Scene>/<Scene>.blend`, `media/<Scene>/<Scene>_<quality>.mp4` (e.g. `Intro_1080p60.mp4`),
`media/<Scene>/stills/t02.00s.png`. Video frames are rendered to a temp folder and deleted
(`--keep-frames` keeps them). A numbered script numbers its outputs, so a series sorts in order, in the
file browser and in a video editor: `p01_vector_map.py` (or `01_vector_map.py`) with scene `VectorMap`
writes `media/01_VectorMap/01_VectorMap_1080p24.mp4`.

In Blender's **Scripting** tab, end the script with `MyVideo().build()` to rebuild it live.

**Projects with shared code.** A scene can import files next to it. For code shared by many folders
(e.g. one look for every chapter of a course), put an empty `animatica.toml` in the project's root:
the runner finds the nearest one above the scene and adds that folder to Python's path, so
`from common.style import *` works from any chapter. See `examples/project/`.

## The look

The default `Theme()` is the house look, **Jewel with glow**: white axes and text on near-black
(`#060607`), lines that glow softly with a halo, a faint white grid, darkened corners and a glossy
floor under 3D axes. **Glow is only for graphs** (axes, curves, vectors, figures on axes): bloom
starts above brightness 1, and text and flat graphics sit exactly at their colour, so they never glow. Curves, points and vectors take gem tones in this order (red is never next
to green, so colour-blind viewers can tell neighbouring curves apart):

| order | colour | name in Tex / `DEFAULT[...]` |
|---|---|---|
| 1 | `#EF476F` | `red` (also `pink`) |
| 2 | `#3AA0D8` | `blue` |
| 3 | `#FFD166` | `gold` |
| 4 | `#9B5DE5` | `purple` |
| 5 | `#2FBF71` | `green` |

One colour is the **highlight** (`Theme.highlight`, default `gold`): Riemann rectangles use it, and
equations can too: `Tex(r"\int_0^1 x^2\,dx = \color{highlight}{?}")`; in Python `DEFAULT["highlight"]`.

Everything is a `Theme` field. Objects use the shared `DEFAULT` theme, so changing it at the top of
a file changes the whole video:

```python
DEFAULT.update(look="flat", bloom=0, vignette=1, floor=False)   # no glow
DEFAULT.update(highlight="pink")
DEFAULT.update(font="sans", graph_font="libertine")   # Fira Sans text, Libertine on graphs (axes, point labels)
```

`docs/palettes.html` compares other palettes (dark, light and coloured backgrounds).

`examples/plain.py` shows the default look, `examples/showcase.py` the glowing one.

## Contents

| Module | What |
|---|---|
| `scene.py` | `Scene` (timeline in seconds, `play`, `wait`, `at=`, `background=`, `mark`, `build`), `Camera` (`flat`, `orbit`, `frame`) |
| `axes.py` | `Axes` (2D), `ThreeDAxes`, `NumberLine`, `Grid`, `c2p()` coordinate -> world position; per-axis `colors` |
| `shapes.py` | `Dot`, `DashedLine`, `Group` (also usable without axes) |
| `lines.py` | `Line`, `Arrow` (tips, bend), `Vector` (components, plus), `Arc`, `Circle`, `Angle`, `Path` (winding), `LiveArrow` (follows moving ends): strokes that draw themselves |
| `regions.py` | `Area`, `Riemann`, `Polygon` (filled shapes with outlines; `Refine` splits rectangles) |
| `surface.py` | `Surface`: `ax.surface(f)` |
| `plot.py` | `Graph`: `ax.plot(f)`, `ax.plot_parametric(f)` |
| `tex.py` | `Tex`: LaTeX via latex + dvisvgm; `eq.part("x^2")` picks a term |
| `graphics.py` | flat pieces: `Shape`, `RoundedRect`, `Card`, `icon`, `Pin`, `car`, `Pulse`, `Wedge`, `Gauge`, `Compass`; `PopIn`, `Drop`, `Reshape`, `GaugeTo` |
| `linear.py` | `Plane` (`ax.plane()`), `ApplyMatrix`, `MatrixTex`: linear maps of the plane |
| `counter.py` | `Number`: a value that `Count` runs to a new value; `Coords`: a live "(x, y)" or [x y] label |
| `marks.py` | `Box`, `Underline`, `Note` (arrow + text) pointing at a term |
| `animations.py` | `Create`, `FadeIn`, `FadeOut`, `FadeTo`, `Write`, `LightUp`, `Transform`, `Refine`, `Indicate`, `Count`, `MoveTo`, `Tug`, `Walk`, `Track`, `HeadToTail`, `MoveCamera`, `OrbitCamera` |
| `declutter.py` | moves overlapping 3D text out of the way along the camera's path |
| `theme.py` | colours, line width, look (`DEFAULT`, the `GLOW` preset): the visual identity |
| `effects.py` | bloom + vignette (compositor), glossy floor; applied by `Scene.build()` |
| `render.py` | engine/GPU setup, stills, MP4 |
| `fingerprint.py` | scene fingerprint used to skip unchanged renders |
| `config.py` | quality presets (l, p, m, h, k) |
| `cli.py`, `runner.py` | the `animatica` command and its Blender-side runner |
| `progress.py`, `report.py` | terminal progress display / progress messages sent from Blender |

## Conventions

- World Z is up. 2D content lives in the XZ plane; the default camera looks along +Y at it.
- Everything animated is ordinary keyframes: open `media/<Scene>/<Scene>.blend` and scrub or edit by hand.
- Visual tests: `examples/` (render with `animatica <file> -a -s` after changes and compare).
