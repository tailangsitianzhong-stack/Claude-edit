"""Shared drawing, sound synthesis and encoding for the Shorts generators.

All coordinates are in final 1080x1920 pixels; frames are drawn at 2x and reduced.
"""
import subprocess
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, SS, FPS = 1080, 1920, 2, 30
SR = 44100
OUT = Path(__file__).resolve().parent.parent / "out"
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def back_out(x):
    x = clamp(x) - 1
    return 1 + 2.7 * x ** 3 + 1.7 * x ** 2


def mix(c1, c2, t):
    return tuple(int(a + (b - a) * clamp(t)) for a, b in zip(c1, c2))


@lru_cache(maxsize=256)
def font(size):
    return ImageFont.truetype(FONT, size)


class Canvas:
    def __init__(self, base):
        self.img = base.copy()
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def circle(self, x, y, r, fill=None, outline=None, width=0):
        self.ellipse(x, y, r, r, fill, outline, width)

    def ellipse(self, x, y, rx, ry, fill=None, outline=None, width=0):
        if rx <= 0 or ry <= 0:
            return
        self.d.ellipse([(x - rx) * SS, (y - ry) * SS, (x + rx) * SS, (y + ry) * SS],
                       fill=fill, outline=outline, width=int(width * SS))

    def rect(self, x0, y0, x1, y1, fill=None, radius=0, outline=None, width=0):
        if x1 <= x0 or y1 <= y0:
            return
        self.d.rounded_rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], radius * SS,
                                 fill=fill, outline=outline, width=int(width * SS))

    def poly(self, pts, fill=None, outline=None, width=0):
        p = [(x * SS, y * SS) for x, y in pts]
        self.d.polygon(p, fill=fill)
        if outline:
            self.d.line(p + p[:2], fill=outline, width=int(width * SS), joint="curve")

    def line(self, pts, fill, width):
        self.d.line([(x * SS, y * SS) for x, y in pts], fill=fill,
                    width=int(width * SS), joint="curve")

    def text(self, x, y, s, size, fill=(255, 255, 255), stroke=0,
             stroke_fill=(0, 0, 0), anchor="mm", max_width=940):
        size = int(size)
        if size < 4:
            return
        f = font(size * SS)
        w = f.getlength(s) / SS
        if w > max_width:
            f = font(int(size * SS * max_width / w))
        self.d.text((x * SS, y * SS), s, font=f, fill=fill, anchor=anchor,
                    stroke_width=int(stroke * SS), stroke_fill=stroke_fill)

    def frame(self):
        return self.img.reduce(SS)


def gradient(top, bottom):
    col = np.linspace(0, 1, H * SS)[:, None]
    rows = np.array(top) * (1 - col) + np.array(bottom) * col
    arr = np.repeat(rows[:, None, :], W * SS, axis=1).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


# ---------- sound ----------

def _env(n, attack=0.004, decay=6.0):
    t = np.arange(n) / SR
    return np.minimum(t / attack, 1) * np.exp(-decay * t)


def tone(freq, dur=0.15, decay=18.0, end=None):
    n = int(SR * dur)
    f = np.linspace(freq, end or freq, n)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, decay=decay)


def noise(dur=0.3, decay=12.0, smooth=1, seed=0):
    n = int(SR * dur)
    x = np.random.default_rng(seed).uniform(-1, 1, n)
    if smooth > 1:
        x = np.convolve(x, np.ones(smooth) / smooth, mode="same") * np.sqrt(smooth)
    return x * _env(n, decay=decay)


def chime(notes=(523, 659, 784, 1047), step=0.09):
    out = np.zeros(int(SR * (step * len(notes) + 0.6)))
    for i, f in enumerate(notes):
        s = tone(f, 0.55, 7) + 0.3 * tone(f * 2, 0.55, 10)
        a = int(i * step * SR)
        out[a:a + len(s)] += s
    return out * 0.5


class Soundtrack:
    def __init__(self, seconds):
        self.buf = np.zeros(int(SR * seconds) + SR)
        self.n = int(SR * seconds)

    def add(self, t, sound, gain=1.0):
        a = int(t * SR)
        if 0 <= a < self.n:
            b = min(a + len(sound), len(self.buf))
            self.buf[a:b] += sound[:b - a] * gain

    def beat(self, bpm=112, start=0.0, end=None, gain=0.16):
        """Original two-bar loop: kick, hat and a small bass line."""
        end = self.n / SR if end is None else end
        step = 60 / bpm / 2
        bass = [55, 55, 65.4, 55, 73.4, 65.4, 49, 49]
        i, t = 0, start
        while t < end:
            if i % 2 == 0:
                self.add(t, tone(120, 0.18, 22, end=45), gain * 1.6)
            else:
                self.add(t, noise(0.05, 90, seed=i), gain * 0.5)
            if i % 2 == 0:
                self.add(t, tone(bass[(i // 2) % len(bass)] * 2, 0.24, 9), gain)
            i, t = i + 1, t + step

    def save(self, path):
        x = self.buf[:self.n]
        peak = np.max(np.abs(x)) or 1
        x = np.tanh(x / peak * 1.6) * 0.85
        with wave.open(str(path), "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(SR)
            f.writeframes((x * 32767).astype(np.int16).tobytes())


def render(name, seconds, draw, sound, loop=0.35):
    """draw(t) returns a PIL image of size (W, H); sound is a Soundtrack."""
    OUT.mkdir(exist_ok=True)
    wav, mp4 = OUT / f"{name}.wav", OUT / f"{name}.mp4"
    sound.save(wav)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(wav),
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-af", "loudnorm=I=-15:TP=-1.5", "-ar", "48000", "-c:a", "aac", "-b:a", "160k",
           "-shortest", "-movflags", "+faststart", str(mp4)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    first, n = draw(0), int(seconds * FPS)
    for i in range(n):
        frame = draw(i / FPS)
        u = 1 - (n - 1 - i) / (loop * FPS) if loop else 0  # fade back into frame 0 so replays are seamless
        if u > 0:
            frame = Image.blend(frame, first, min(u, 1))
        p.stdin.write(frame.tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg failed")
    wav.unlink()
    print(mp4)
