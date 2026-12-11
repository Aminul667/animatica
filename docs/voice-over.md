# Voice-over

animatica can put a recording under a video, and tell you when each word of it is spoken so you can
time the animation to the voice. Both are optional: a scene without a voice renders silent.

## Put a recording under the video

Name it in the scene (a path relative to the script, or absolute):

```python
class Intro(Scene):
    voice = "voice/01_intro.mp3"

    def construct(self):
        ...
```

or give it on the command line, which overrides the scene's:

```
animatica p01_intro.py -p --voice takes/01_intro_take2.mp3
```

The voice starts with the video's first frame and is encoded as AAC in the MP4 (by Blender's built-in
FFmpeg; nothing else to install). mp3, wav, m4a, flac and ogg all work. When the render finishes it
says how the lengths compare: `voice-over ends 1.10s before the video`, or that it is longer and its
end is cut off. Stills ignore the voice.

Changing the recording (a new take with the same name) renders the video again.

## Time the animation to the voice

Install the optional extra once (see [installation.md](installation.md)):

```
pip install animatica[timings]         # or animatica[timings-gpu] for an NVIDIA GPU
```

Then:

```
animatica timings voice/01_intro.mp3          # one file
animatica timings voice/                      # every recording in the folder
```

Next to each recording it writes:

- `01_intro.words.txt`: the sentences with their start times, to read;
- `01_intro.words.json`: every word with its start and end, in seconds.

```
   0.00  This is a cubic function.
   2.06  It can always be written as f of x equals a x cubed, plus b x squared, plus c x, plus d,
```

Use those times for `at=`. A good habit is to quote the words above each cue, so the next retime is
easy:

```python
# "If a were zero, the x cubed term would vanish"
self.play(Dim(cubed, 0.2), duration=0.8, at=19.6)
```

Files that already have up-to-date timings are skipped (`-f` redoes them). The audio is processed on
your machine; it is never uploaded.

## Languages

English is the default (`--lang en`, a small fast model). Other languages use the large multilingual
model:

```
animatica timings take.mp3 --lang bn            # Bangla
animatica timings take.mp3 --lang auto          # detect the language
```

The large model is about 3 GB and slow on a CPU; an NVIDIA GPU makes it practical. Recognition is
weaker outside English, and weakest in recordings that mix languages, but timing needs less than a
perfect transcript: the words are already known from your script.

`--prompt` lists words to expect, which helps with technical terms:

```
animatica timings voice/ --prompt "x cubed, discriminant, y-intercept"
```

`--model` chooses any faster-whisper model (e.g. `medium`), `--cpu` keeps it off the GPU.

## Example

`examples/voice.py` makes a short "voice" of three clicks and pops a dot on each one:

```
animatica examples/voice.py -p
```
