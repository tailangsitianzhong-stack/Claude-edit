"""Cuts a player's screen recording of the mod into a vertical Short.

usage: python3 edit_recording.py RECORDING.mkv WORKDIR
The cut list below belongs to the recording of 2026-12-28.
"""
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "shorts"))
from common import FPS, SR, SS, Canvas, back_out, render  # noqa: E402

CROP = (1100, 835, 410, 30)  # keeps the action, drops the HUD, taskbar and watermark
VIEW_W, VIEW_H, VIEW_Y = 1080, 820, 500
# (start, end, speed, label)
CUTS = [
    (212.75, 213.15, 0.35, "hook"), (213.15, 214.30, 1, "nope"), (215.00, 216.00, 1, "stop"),
    (216.50, 217.40, 1, "slow"), (217.50, 219.00, 1, "kids"), (219.00, 219.90, 1, "brother"),
    (220.60, 223.40, 1, "falls"), (240.80, 242.00, 1, "close"), (242.00, 244.00, 1, "launch"),
    (244.00, 246.30, 1, "died"),
]
INK, WHITE, YELLOW, CYAN = (10, 10, 20), (255, 255, 255), (255, 226, 60), (90, 230, 255)


class GameAudio:
    """The recorded game sound, cut the same way as the picture."""

    def __init__(self, recording, total):
        raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", recording, "-f", "f32le", "-ac", "1",
                                       "-ar", str(SR), "-"])
        source = np.frombuffer(raw, np.float32)
        self.out = np.zeros(int(total * SR))
        at = 0
        for start, end, speed, _ in CUTS:
            clip = source[int(start * SR):int(end * SR)].astype(float)
            if speed != 1:
                clip = np.interp(np.arange(0, len(clip), speed), np.arange(len(clip)), clip)
            fade = int(0.008 * SR)
            clip[:fade] *= np.linspace(0, 1, fade)
            clip[-fade:] *= np.linspace(1, 0, fade)
            end_at = min(at + len(clip), len(self.out))
            self.out[at:end_at] = clip[:end_at - at]
            at = end_at

    def save(self, path):
        x = self.out / (np.max(np.abs(self.out)) or 1) * 0.89
        with wave.open(str(path), "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(SR)
            f.writeframes((x * 32767).astype(np.int16).tobytes())


def main(recording, work):
    frames = work / "cut"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir(parents=True)
    w, h, x, y = CROP
    files, marks, clock = [], {}, 0.0
    for start, end, speed, label in CUTS:
        folder = frames / label
        folder.mkdir()
        subprocess.check_call(
            ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(end - start), "-i", recording,
             "-vf", f"setpts=(PTS-STARTPTS)/{speed},fps={FPS},crop={w}:{h}:{x}:{y}", "-q:v", "2",
             str(folder / "%04d.jpg")])
        got = sorted(folder.glob("*.jpg"))
        marks[label] = (clock, clock + len(got) / FPS)
        clock += len(got) / FPS
        files += got
    total = len(files) / FPS

    captions = [  # label, delay, lines
        ("hook", 0, [("finally...", WHITE), ("DIAMONDS!", CYAN)]),
        ("nope", 0, [("uh... what?", WHITE)]),
        ("falls", 0, [("uh oh.", WHITE)]),
        ("died", 0.0, [("worth it?", YELLOW)]),
    ]

    def draw(t):
        game = Image.open(files[min(int(t * FPS), len(files) - 1)]).convert("RGB")
        back = game.resize((int(1920 * game.width / game.height), 1920))
        back = back.crop(((back.width - 1080) // 2, 0, (back.width - 1080) // 2 + 1080, 1920))
        back = ImageEnhance.Brightness(back.resize((270, 480)).filter(ImageFilter.GaussianBlur(5))
                                       .resize((1080, 1920))).enhance(0.45)
        back.paste(game.resize((VIEW_W, VIEW_H), Image.LANCZOS), (0, VIEW_Y))
        c = Canvas(back.resize((1080 * SS, 1920 * SS)))
        for label, delay, lines in captions:
            a, b = marks[label]
            if a + delay <= t < b:
                for k, (text, colour) in enumerate(lines):
                    size = 100 * (1 if label == "hook" else back_out((t - a - delay) / 0.2))
                    c.text(540, 270 + k * 115, text, size, colour, 10, INK)
        if marks["died"][0] <= t:  # the death message shows the player's name
            c.rect(150, VIEW_Y + 228, 930, VIEW_Y + 278, (60, 30, 24), 8)
            c.text(540, VIEW_Y + 253, "YOU fell from a high place", 34, WHITE)
        return c.frame()

    print("length", round(total, 1), {k: round(v[0], 1) for k, v in marks.items()})
    render("G_runaway_player_01", total, draw, GameAudio(recording, total), loop=0.0001)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
