"""Terminal progress display for the `animatica` command: named stages with a spinner and a clock,
and a progress bar when the work is countable (samples of a still, frames of a video).
Falls back to plain lines when the output is not a terminal (e.g. redirected to a file)."""
import sys
import threading
import time

FANCY = dict(spin="⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏", ok="✓", bad="✗", full="█", empty="░")
PLAIN = dict(spin="|/-\\", ok="+", bad="x", full="#", empty="-")


def _fmt(seconds):
    seconds = int(seconds)
    return f"{seconds // 60}:{seconds % 60:02d}"


class Display:
    def __init__(self, stream=None, width=24):
        self.out = stream or sys.stdout
        self.tty = hasattr(self.out, "isatty") and self.out.isatty()
        self.width = width
        try:
            "".join(FANCY.values()).encode(getattr(self.out, "encoding", None) or "ascii")
            self.sym = FANCY
        except (UnicodeEncodeError, LookupError):
            self.sym = PLAIN
        self.t_start = time.time()
        self.label = None
        self.t_stage = None
        self.count = None          # (done, total, unit)
        self._lock = threading.Lock()
        self._i = 0
        self._stop = threading.Event()
        self._thread = None
        if self.tty:
            self._thread = threading.Thread(target=self._loop, daemon=True)
            self._thread.start()

    # ------------------------------------------------------------ public
    def stage(self, label):
        """Start a new stage (the previous one is marked done)."""
        with self._lock:
            self._end_stage()
            self.label, self.t_stage, self.count = label, time.time(), None
            if self.tty:
                self._draw()

    def progress(self, done, total, unit):
        with self._lock:
            self.count = (done, total, unit)
            if self.tty:
                self._draw()

    def line(self, text):
        """A permanent message line (result, warning) above the live line."""
        with self._lock:
            self._clear()
            self._write(text + "\n")
            if self.tty and self.label:
                self._draw()

    def done(self, text=None):
        with self._lock:
            self._end_stage()
            self.label = None
            if text:
                self._write(text + "\n")
        self._stop.set()

    def fail(self):
        with self._lock:
            if self.label:
                self._clear()
                self._write(f"{self.sym['bad']} {self.label}  [{_fmt(time.time() - self.t_stage)}]\n")
                self.label = None
        self._stop.set()

    # ------------------------------------------------------------ internals
    def _end_stage(self):
        if self.label:
            self._clear()
            self._write(f"{self.sym['ok']} {self.label}  [{_fmt(time.time() - self.t_stage)}]\n")

    def _loop(self):
        while not self._stop.wait(0.12):
            with self._lock:
                if self.label:
                    self._i += 1
                    self._draw()

    def _draw(self):
        elapsed = time.time() - self.t_stage
        if self.count and self.count[1]:
            done, total, unit = self.count
            frac = max(0.0, min(1.0, done / total))
            fill = int(frac * self.width)
            bar = self.sym["full"] * fill + self.sym["empty"] * (self.width - fill)
            eta = ""
            if 0 < frac < 1 and elapsed > 2:
                eta = f"  ETA {_fmt(elapsed / frac - elapsed)}"
            text = f"{self.label}  [{bar}] {done}/{total} {unit}  {int(frac * 100):3d}%  {_fmt(elapsed)}{eta}"
        else:
            spin = self.sym["spin"]
            text = f"{spin[self._i % len(spin)]} {self.label} ...  {_fmt(elapsed)}"
        self._write("\r" + text + "\033[K")

    def _clear(self):
        if self.tty:
            self._write("\r\033[K")

    def _write(self, s):
        try:
            self.out.write(s)
            self.out.flush()
        except (UnicodeEncodeError, OSError):
            pass
