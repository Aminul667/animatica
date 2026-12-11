# Installation

animatica has three parts that are installed separately:

| What | Why | How |
|---|---|---|
| **Python 3.10 or newer** | runs the `animatica` command | [python.org](https://www.python.org/downloads/) |
| **Blender 5.x** (tested with 5.3) | builds and renders every scene; your scene code runs inside Blender's own Python | [blender.org](https://www.blender.org/download/) |
| **A LaTeX distribution** with `latex` and `dvisvgm` | turns every `Tex` (equations, labels, axis numbers) into shapes | MiKTeX or TeX Live, below |

Optional:

| What | Why | How |
|---|---|---|
| faster-whisper | `animatica timings`: when each word of a voice-over is spoken | `pip install animatica[timings]` |
| NVIDIA CUDA libraries | the same, on an NVIDIA GPU (much faster for large models) | `pip install animatica[timings-gpu]` |

No separate FFmpeg is needed: videos (and their sound) are encoded by the FFmpeg built into Blender.

**Platform.** animatica currently supports **Windows** (10 and 11). Mac and Linux are planned; the
operating-system code is kept in one module (`animatica/system.py`) for that.

## 1. Python and animatica

Install Python 3.10 or newer, then animatica:

```
pip install animatica                  # once it is published
pip install -e path/to/animatica       # from a copy of the repository (changes take effect at once)
```

Check: `animatica --help` lists the options.

## 2. Blender

Install Blender 5.x from blender.org (the standard installer). animatica looks for it in
`C:\Program Files\Blender Foundation\` and picks the newest version there. If Blender is somewhere
else, or you want a particular version:

```
animatica --set-blender "D:/Apps/Blender 5.3/blender.exe"
```

This is remembered (in `%APPDATA%\animatica\config.json`). `--blender PATH` chooses one for a single
run, and the `ANIMATICA_BLENDER` environment variable works too.

Rendering uses the GPU when Blender can see one (EEVEE always uses it; Cycles is switched to it).

## 3. LaTeX

Every `Tex`, and the numbers on axes, go through `latex` and `dvisvgm`. Install one of:

- **MiKTeX** (Windows): [miktex.org](https://miktex.org/download). After installing, open MiKTeX
  Console → Settings and set **"Always install missing packages on-the-fly"** to **Yes**. animatica
  runs LaTeX in the background, where MiKTeX cannot ask you; with "Ask me", a missing package makes
  the render fail.
- **TeX Live**: [tug.org/texlive](https://tug.org/texlive/), the full scheme (it includes everything).

`latex` and `dvisvgm` must be on the PATH: in a new terminal, `latex --version` and
`dvisvgm --version` should both answer.

The LaTeX packages animatica uses (MiKTeX installs them on first use; TeX Live full has them all):

| Package | Used for |
|---|---|
| `standalone`, `amsmath`, `amssymb`, `amsfonts`, `xcolor` | always |
| `libertine`, `newtxmath` | the default font on graphs and equations (Linux Libertine) |
| `FiraSans`, `newtxsf` | the `sans` font for titles and captions |
| `mathpazo`, `eulervm`, `arev`, `fourier`, `newtxtext`, `kpfonts` | only if a theme chooses that font |

## 4. Check everything

```
cd path/to/animatica/examples
animatica plain.py Plain2D -s
```

The first run takes longer (LaTeX fills its cache). It should end with
`still: ...\examples\media\Plain2D\stills\t....png`. Open that image: axes, numbers and a curve.

## Optional: voice-over timings

```
pip install animatica[timings]         # CPU
pip install animatica[timings-gpu]     # NVIDIA GPU: adds the CUDA libraries
```

The speech model downloads once, the first time it is used (about 0.5 GB for English, 3 GB for the
large multilingual model). See [voice-over.md](voice-over.md).

## Troubleshooting

| Problem | Fix |
|---|---|
| `Blender not found` | `animatica --set-blender "C:/.../blender.exe"` |
| `LaTeX error in '...'` | the message quotes LaTeX's own error. A typo in the equation, or (MiKTeX) a missing package: set on-the-fly installs to Yes, or install it in MiKTeX Console |
| `dvisvgm failed` | check `dvisvgm --version` works in a new terminal; reinstall/update the TeX distribution |
| Render is very slow | check Blender sees your GPU: Blender → Edit → Preferences → System |
| `animatica timings needs faster-whisper` | `pip install animatica[timings]` |
| timings says "GPU not usable" | `pip install animatica[timings-gpu]`; it carries on on the CPU meanwhile |
