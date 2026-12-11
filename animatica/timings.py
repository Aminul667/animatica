"""`animatica timings`: when each word of a voice-over is spoken (optional; runs in normal Python).

    animatica timings voice/04_three_roots.mp3              English (the default), fast small model
    animatica timings voice/4.1_cubic_graphs/               every audio file in the folder
    animatica timings take.mp3 --lang bn                    Bangla: the large model, on the GPU if there is one
    animatica timings take.mp3 --prompt "cubic, discriminant"   words to expect (helps with terms)

Writes next to each audio file:
    <name>.words.json   every word with its start and end in seconds, and the sentences
    <name>.words.txt    the sentences with their start times, to read

Needs faster-whisper, which plain animatica never loads:
    pip install faster-whisper                                   (CPU)
    pip install nvidia-cublas-cu12 "nvidia-cudnn-cu12>=9,<10"    (also, for an NVIDIA GPU)
The speech model downloads once, the first time it is used. The audio never leaves the machine.
"""
import argparse
import glob
import json
import os
import sys

AUDIO = (".mp3", ".wav", ".m4a", ".flac", ".ogg")
MODELS = {"en": "small.en"}          # any other language: DEFAULT_MODEL
DEFAULT_MODEL = "large-v3"


def _cuda_dlls():
    """On Windows the CUDA libraries from the nvidia-* pip packages are not on the search path."""
    try:
        import nvidia
    except ImportError:
        return
    for root in nvidia.__path__:
        for d in glob.glob(os.path.join(root, "*", "bin")):
            os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")
            if hasattr(os, "add_dll_directory"):
                os.add_dll_directory(d)


def _files(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            out += sorted(f for f in glob.glob(os.path.join(p, "*")) if f.lower().endswith(AUDIO))
        elif os.path.isfile(p):
            out.append(p)
        else:
            sys.exit(f"Not found: {p}")
    return out


def _load(model_name, cpu):
    from faster_whisper import WhisperModel
    import ctranslate2
    if not cpu and ctranslate2.get_cuda_device_count() > 0:
        try:
            return WhisperModel(model_name, device="cuda", compute_type="float16"), "GPU"
        except Exception as e:                                  # missing CUDA libraries: carry on, slower
            print(f"  GPU not usable ({e.__class__.__name__}: {e}); using the CPU")
    return WhisperModel(model_name, device="cpu", compute_type="int8"), "CPU"


def decode(path, rate=16000):
    """The audio as 16 kHz mono float32, which the model takes. Decoded here, not by faster-whisper,
    whose own decoder breaks on newer PyAV versions."""
    import av
    import numpy as np
    chunks = []
    with av.open(path) as box:
        res = av.AudioResampler(format="s16", layout="mono", rate=rate)
        for frame in box.decode(audio=0):
            for out in res.resample(frame):
                chunks.append(out.to_ndarray().reshape(-1))
        for out in res.resample(None):                          # flush
            chunks.append(out.to_ndarray().reshape(-1))
    return np.concatenate(chunks).astype(np.float32) / 32768.0


def transcribe(model, path, lang, prompt):
    segments, info = model.transcribe(decode(path), language=lang, word_timestamps=True, initial_prompt=prompt,
                                      vad_filter=False, beam_size=5)
    sents, words = [], []
    for seg in segments:
        sents.append({"start": round(seg.start, 2), "end": round(seg.end, 2), "text": seg.text.strip()})
        for w in seg.words or []:
            words.append({"word": w.word.strip(), "start": round(w.start, 2), "end": round(w.end, 2),
                          "p": round(w.probability, 2)})
    return {"audio": os.path.basename(path), "language": info.language, "length": round(info.duration, 2),
            "sentences": sents, "words": words}


def main(argv=None):
    p = argparse.ArgumentParser(prog="animatica timings",
                                description="Find when each word of a voice-over is spoken (needs faster-whisper).")
    p.add_argument("audio", nargs="+", help="audio file(s) or folder(s)")
    p.add_argument("--lang", default="en", help="language code: en (default), bn, ...; 'auto' to detect")
    p.add_argument("--model", help=f"speech model (default: {MODELS['en']} for en, {DEFAULT_MODEL} otherwise)")
    p.add_argument("--prompt", help="words to expect, e.g. the terms of the topic")
    p.add_argument("--cpu", action="store_true", help="do not use the GPU")
    p.add_argument("-f", "--force", action="store_true", help="redo files that already have timings")
    args = p.parse_args(argv)

    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        sys.exit("animatica timings needs faster-whisper:\n    pip install faster-whisper\n"
                 "and for an NVIDIA GPU also:\n    pip install nvidia-cublas-cu12 \"nvidia-cudnn-cu12>=9,<10\"")
    _cuda_dlls()
    lang = None if args.lang == "auto" else args.lang
    model_name = args.model or MODELS.get(lang, DEFAULT_MODEL)

    todo = []
    for f in _files(args.audio):
        out = os.path.splitext(f)[0] + ".words.json"
        if not args.force and os.path.isfile(out) and os.path.getmtime(out) >= os.path.getmtime(f):
            print(f"{os.path.basename(f)}: timings up to date (-f to redo)")
        else:
            todo.append((f, out))
    if not todo:
        return
    print(f"Loading {model_name} (downloads once, the first time)...")
    model, where = _load(model_name, args.cpu)
    print(f"  on the {where}")
    for f, out in todo:
        print(f"{os.path.basename(f)} ...", flush=True)
        r = transcribe(model, f, lang, args.prompt)
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(r, fh, ensure_ascii=False, indent=1)
        with open(os.path.splitext(out)[0] + ".txt", "w", encoding="utf-8") as fh:
            for s in r["sentences"]:
                fh.write(f"{s['start']:7.2f}  {s['text']}\n")
        print(f"  {len(r['words'])} words, {r['length']:.1f} s -> {os.path.basename(out)}")


if __name__ == "__main__":
    main()
