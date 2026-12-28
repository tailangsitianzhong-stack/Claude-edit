"""Films "He has no idea." inside Minecraft on a virtual screen and edits it into a Short.

usage: python3 film.py WORKDIR [--edit-only]     (needs Xvfb, ffmpeg, Gradle and Java 21)
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "shorts"))
from common import FPS, SR, Soundtrack, noise, render  # noqa: E402

WORK = Path(sys.argv[1]).resolve()
RAW, LOG = WORK / "raw.mkv", WORK / "game.log"
DISPLAY = ":94"
VIEW_W, VIEW_H, VIEW_Y = 1080, 1200, 360
CAPTION = "He has no idea."
NAME = "I_tnt_plate_02"
NEAR_MISSES = (80, 232, 292)  # ticks of Director.WALK at which he all but steps on the plate


def capture():
    project = WORK / "project"
    shutil.rmtree(project, ignore_errors=True)
    source = project / "src/main/java/lastblob/film"
    source.mkdir(parents=True)
    (project / "src/main/resources").mkdir(parents=True)
    for name in ("build.gradle", "settings.gradle", "gradle.properties"):
        shutil.copy(ROOT / "mods/runaway-diamond" / name, project / name)
    shutil.copy(HERE / "Director.java", source)
    (project / "src/main/resources/fabric.mod.json").write_text(json.dumps({
        "schemaVersion": 1, "id": "film", "version": "1.0.0", "environment": "client",
        "entrypoints": {"client": ["lastblob.film.Director"]},
        "depends": {"minecraft": "1.21.1", "fabric-api": "*"}}))
    with open(project / "build.gradle", "a") as f:
        f.write("loom { runs { film { client(); runDir 'build/film'\n"
                f"    programArgs '--width', '{VIEW_W}', '--height', '{VIEW_H}' }} }} }}\n")
    run = project / "build/film"
    run.mkdir(parents=True)
    (run / "options.txt").write_text(
        "onboardAccessibility:false\npauseOnLostFocus:false\nrenderDistance:8\nsimulationDistance:8\n"
        "guiScale:2\ntutorialStep:none\nsoundCategory_master:0.0\nmaxFps:45\nenableVsync:false\n"
        "bobView:false\nfovEffectScale:0.0\ngraphicsMode:1\n")

    screen = subprocess.Popen(["Xvfb", DISPLAY, "-screen", "0", f"{VIEW_W}x{VIEW_H}x24"])
    grab = None
    try:
        time.sleep(2)
        with open(LOG, "w") as log:
            game = subprocess.Popen(["gradle", "runFilm", "--console=plain"], cwd=project, stdout=log,
                                    stderr=subprocess.STDOUT, env={**os.environ, "DISPLAY": DISPLAY})
            deadline = time.time() + 540
            while game.poll() is None and time.time() < deadline:
                text = LOG.read_text(errors="ignore")
                if grab is None and " START" in text:
                    grab = subprocess.Popen(
                        ["ffmpeg", "-y", "-loglevel", "error", "-use_wallclock_as_timestamps", "1",
                         "-f", "x11grab", "-draw_mouse", "0", "-framerate", "30",
                         "-video_size", f"{VIEW_W}x{VIEW_H}", "-i", DISPLAY,
                         "-copyts", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "14", str(RAW)],
                        stdin=subprocess.PIPE)
                if grab and grab.poll() is None and " END" in text:
                    grab.communicate(b"q")
                time.sleep(0.2)
            if game.poll() is None:
                game.kill()
                raise RuntimeError("game did not finish, see " + str(LOG))
    finally:
        if grab and grab.poll() is None:
            grab.communicate(b"q")
        screen.terminate()


def events():
    start = float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=start_time", "-of", "csv=p=0", str(RAW)]))
    out = []
    for line in LOG.read_text(errors="ignore").splitlines():
        if "EVENT " in line:
            ms, what = line.split("EVENT ", 1)[1].split(" ", 1)
            out.append(((int(ms) / 1000 - start) / 2, what.strip()))  # half speed, played at 2x
    return out


def game_sound(name):
    """A sound file from the game's own assets, as samples."""
    assets = Path.home() / ".gradle/caches/fabric-loom/assets"
    index = json.loads(next(assets.glob("indexes/1.21.1*.json")).read_text())["objects"]
    digest = index[f"minecraft/sounds/{name}.ogg"]["hash"]
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(assets / "objects" / digest[:2] / digest),
                                   "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"])
    return np.frombuffer(raw, np.float32).astype(float)


def boom():
    """The deep "dun" of meme edits, synthesised here so that no one else's recording is used."""
    t = np.arange(int(SR * 1.6)) / SR
    pitch = 42 + 75 * np.exp(-9 * t)
    dry = np.sin(2 * np.pi * np.cumsum(pitch) / SR) * np.exp(-2.8 * t)
    dry = np.tanh(3.5 * dry) * np.minimum(t / 0.004, 1)  # overtones, so phone speakers can carry it
    click = noise(0.06, 60, smooth=5)
    dry[:len(click)] += 0.6 * click
    out = dry.copy()
    for delay, gain in ((0.09, 0.3), (0.17, 0.2), (0.29, 0.13), (0.43, 0.08)):  # a small room
        d = int(delay * SR)
        out[d:] += gain * dry[:-d]
    return out


def edit():
    frames = WORK / "frames"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir()
    subprocess.check_call(["ffmpeg", "-v", "error", "-i", str(RAW), "-vf", f"setpts=(PTS-STARTPTS)/2,fps={FPS}",
                           "-q:v", "2", str(frames / "%05d.jpg")])
    files = sorted(frames.glob("*.jpg"))
    log = events()
    assert any(w.startswith("STEP") for _, w in log), "the villager never walked, see " + str(LOG)
    bad = [w for _, w in log if w.startswith(("BOOM", "TOO-CLOSE"))]
    assert not bad, bad
    end = min(next(t for t, w in log if w == "END"), len(files) / FPS)
    print("length", round(end, 1), "steps", sum(w.startswith("STEP") for _, w in log))

    snd = Soundtrack(end)
    grass = [game_sound(f"step/grass{i}") for i in range(1, 5)]  # TNT sounds like grass underfoot
    idle = [game_sound(f"mob/villager/idle{i}") for i in (1, 2, 3)]
    steps = hums = 0
    for t, what in log:
        if what.startswith("STEP"):
            near = min(1.0, 3.5 / max(float(what.split()[1]), 1))
            snd.add(t, grass[steps % 4], 1.4 * near)
            steps += 1
        elif what.startswith("HMM"):
            snd.add(t, idle[hums % 3], 1.5)
            hums += 1

    for tick in NEAR_MISSES:
        snd.add(end - (300 - tick) / 20 + 0.1, boom(), 0.8)  # +0.1: the picture trails the server a little
    snd.buf[:SR] += snd.buf[snd.n:snd.n + SR]  # the last one rings on into the next loop

    font = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", 64)

    def draw(t):
        img = Image.new("RGB", (1080, 1920))
        img.paste(Image.open(files[min(int(t * FPS), len(files) - 1)]).convert("RGB"), (0, VIEW_Y))
        ImageDraw.Draw(img).text((540, VIEW_Y + 210), CAPTION, font=font, fill=(255, 255, 255), anchor="mm",
                                 stroke_width=5, stroke_fill=(0, 0, 0))
        return img

    render(NAME, end, draw, snd, loop=0)


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if "--edit-only" not in sys.argv:
        capture()
    edit()
