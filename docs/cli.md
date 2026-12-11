# The `animatica` command

```
animatica FILE [SCENE ...] [options]
animatica timings AUDIO ... [options]
```

`animatica` runs in your normal Python and starts Blender in the background to build and render the
scene. If the file holds one scene, its name can be left out.

## Rendering

| Option | What |
|---|---|
| *(none)* | the video at preview quality, 540p at 24 fps |
| `-ql` / `-qp` / `-qm` / `-qh` / `-qk` | 480p15 / 540p24 (default) / 720p30 / 1080p60 / 2160p60 |
| `--fps N` | another frame rate with any quality, e.g. `-qh --fps 24` for 1080p24 |
| `-s`, `--last-frame` | only a still of the last frame (PNG) |
| `--at 1.5,4,7.2` | only stills at these times, in seconds |
| `-p`, `--open` | open the result when done |
| `-a`, `--all` | every scene in the file |
| `--blend` | only build the `.blend` file, render nothing |
| `--voice AUDIO` | lay this recording under the video (overrides the scene's `voice`; see [voice-over.md](voice-over.md)) |
| `--keep-frames` | keep the video's PNG frames in `<video>_frames/` |
| `-f`, `--force` | render even if nothing changed since the last render |
| `--blender PATH` | use this `blender.exe` for this run |
| `--set-blender PATH` | remember this `blender.exe` for future runs |

Examples:

```
animatica my_video.py MyVideo          preview video
animatica my_video.py MyVideo -s       last frame as a PNG
animatica my_video.py MyVideo --at 2,4 stills at 2 s and 4 s
animatica my_video.py MyVideo -qh --fps 24 -p   final 1080p24, opened when done
animatica my_video.py -a               every scene in the file
```

While it runs, the terminal shows each stage (starting Blender, building, saving, rendering, joining
the MP4) with a clock, and a progress bar with the time left.

## Outputs

Everything goes into `media/` next to the script:

| File | What |
|---|---|
| `media/<Scene>/<Scene>.blend` | the built scene: open it in Blender to scrub or edit by hand |
| `media/<Scene>/<Scene>_<quality>.mp4` | the video, e.g. `Intro_1080p24.mp4` |
| `media/<Scene>/stills/t02.00s.png` | stills, named by their time |

A numbered script numbers its outputs, so a series sorts in order: `p01_vector_map.py` (or
`01_vector_map.py`) with scene `VectorMap` writes `media/01_VectorMap/01_VectorMap_1080p24.mp4`.

Video frames are rendered to a temporary folder and deleted after joining (`--keep-frames` keeps them).

## Skipping unchanged renders

After building, the scene's fingerprint (objects, keyframes, geometry, materials, camera, render
settings, and the voice-over file) is compared with the one that made the existing output
(`media/<Scene>/.animatica_cache.json`). If they match, the render is skipped. Any change, even one
colour digit, renders again; `-f` always renders.

## Shared code

A scene can import files next to it. For code shared by many folders (one look for every chapter of a
course), put an empty `animatica.toml` in the project's top folder: the runner finds the nearest one
above the scene and adds that folder to Python's path, so `from common.style import *` works from any
chapter. See `examples/project/`.

## Inside Blender

In Blender's **Scripting** tab, end the script with `MyScene().build()` to build the scene live.

## `animatica timings`

When each word of a voice-over is spoken. Optional: needs `pip install animatica[timings]`. See
[voice-over.md](voice-over.md).

| Option | What |
|---|---|
| `AUDIO ...` | audio files, or folders (every mp3/wav/m4a/flac/ogg in them) |
| `--lang CODE` | `en` (default), `bn`, any Whisper language code; `auto` to detect |
| `--model NAME` | the speech model (default `small.en` for English, `large-v3` otherwise) |
| `--prompt TEXT` | words to expect, e.g. technical terms |
| `--cpu` | do not use the GPU |
| `-f`, `--force` | redo files that already have timings |

Writes `<name>.words.txt` (sentences with start times) and `<name>.words.json` (every word with its
start and end) next to each recording.
