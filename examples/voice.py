"""A video with a voice-over: the Scene's `voice`, or --voice on the command line.

    animatica voice.py -p                        the video, with three clicks under it
    animatica voice.py -p --voice my_take.mp3    the same video with another audio file

Here the "voice" is made on the spot (voice_demo.wav, three clicks at 1, 2 and 3 s), so the
example needs no recording; each dot pops in on its click. To time a real voice-over, see
`animatica timings`.
"""
import math
import os
import struct
import wave

from animatica import *  # noqa: F403

CLICKS = (1.0, 2.0, 3.0)
WAV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "media", "voice_demo.wav")


def make_clicks(path, length=4.5, rate=44100):
    """A short mono wav: silence with a 40 ms beep at each time in CLICKS."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    frames = bytearray()
    for i in range(int(length * rate)):
        t = i / rate
        on = any(c <= t < c + 0.04 for c in CLICKS)
        frames += struct.pack("<h", int(12000 * math.sin(2 * math.pi * 880 * t)) if on else 0)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(bytes(frames))


if not os.path.isfile(WAV):
    make_clicks(WAV)


class Voice(Scene):
    voice = "media/voice_demo.wav"       # relative to this script

    def construct(self):
        self.camera.flat(center=(0, 0), width=8)
        dots = [Dot((x, 0, 0), radius=0.25) for x in (-2, 0, 2)]
        for d, t in zip(dots, CLICKS):
            self.play(Create(d), duration=0.25, at=t)
        self.wait(1.0)
