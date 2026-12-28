"""Films the story inside Minecraft on a virtual screen and edits it into a Short.

usage: python3 film.py WORKDIR     (needs Xvfb, ffmpeg, Gradle and Java 21)
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
MOD = HERE.parent
sys.path.insert(0, str(MOD.parent.parent / "shorts"))
from common import FPS, SR, Canvas, Soundtrack, back_out, render, tone  # noqa: E402

WORK = Path(sys.argv[1]).resolve()
RAW, LOG = WORK / "raw.mkv", WORK / "game.log"
DISPLAY = ":93"


def capture():
    project = WORK / "project"
    shutil.rmtree(project, ignore_errors=True)
    shutil.copytree(MOD, project, ignore=shutil.ignore_patterns("build", ".gradle", "director"))
    shutil.copy(HERE / "Director.java", project / "src/main/java/lastblob/runaway/")
    ore = project / "src/main/java/lastblob/runaway/RunawayOre.java"
    head = "private void title(String line, ChatFormatting colour) {\n"
    assert head in ore.read_text()
    # the video has its own captions, so the in-game titles stay off while filming
    ore.write_text(ore.read_text().replace(head, head + "        if (true) return;\n"))
    meta = project / "src/main/resources/fabric.mod.json"
    data = json.loads(meta.read_text())
    data["entrypoints"]["client"].append("lastblob.runaway.Director")
    meta.write_text(json.dumps(data))
    with open(project / "build.gradle", "a") as f:
        f.write("loom { runs { film { client(); runDir 'build/film'\n"
                "    programArgs '--width', '1080', '--height', '1920' } } }\n")
    run = project / "build/film"
    run.mkdir(parents=True)
    (run / "options.txt").write_text(
        "onboardAccessibility:false\npauseOnLostFocus:false\nrenderDistance:5\nsimulationDistance:5\n"
        "guiScale:2\ntutorialStep:none\nsoundCategory_master:0.0\nmaxFps:45\nenableVsync:false\n"
        "bobView:false\nfovEffectScale:0.0\ngraphicsMode:1\n")

    screen = subprocess.Popen(["Xvfb", DISPLAY, "-screen", "0", "1080x1920x24"])
    grab = None
    try:
        time.sleep(2)
        with open(LOG, "w") as log:
            game = subprocess.Popen(["gradle", "runFilm", "--console=plain"], cwd=project, stdout=log,
                                    stderr=subprocess.STDOUT, env={**os.environ, "DISPLAY": DISPLAY})
            deadline = time.time() + 480
            while game.poll() is None and time.time() < deadline:
                text = LOG.read_text(errors="ignore")
                if grab is None and " START" in text:
                    grab = subprocess.Popen(
                        ["ffmpeg", "-y", "-loglevel", "error", "-use_wallclock_as_timestamps", "1",
                         "-f", "x11grab", "-framerate", "30", "-video_size", "1080x1920", "-i", DISPLAY,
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


def pitched(sound, pitch):
    return np.interp(np.arange(0, len(sound), pitch), np.arange(len(sound)), sound)


SOUNDS = {  # line spoken in game -> (asset, pitch, volume), matching what the mod plays
    "SMALL NOPE!": [("mob/villager/no1", 1.6, 1.0)],
    "SMALL HEY! STOP IT!": [("mob/villager/hit1", 1.7, 0.9)],
    "SMALL you're SO slow lol": [("mob/villager/yes1", 1.8, 0.9)],
    "SMALL I have kids!!": [("mob/villager/idle1", 1.9, 0.9)],
    "SMALL BIG BROTHER!!!": [("mob/villager/yes2", 1.5, 1.2)],
    "SMALL get him!!": [("mob/villager/yes2", 1.9, 1.0)],
    "SMALL hehehe": [("mob/villager/yes3", 1.9, 1.0)],
    "BOSS NOPE!": [("mob/villager/no2", 0.5, 1.6), ("mob/ravager/roar1", 1.0, 0.8)],
    "LAND": [("random/explode1", 0.6, 1.4)],
    "STEP": [("mob/ravager/step1", 0.6, 1.0)],
}


def edit():
    frames = WORK / "frames"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir()
    subprocess.check_call(["ffmpeg", "-v", "error", "-i", str(RAW), "-vf", f"setpts=(PTS-STARTPTS)/2,fps={FPS}",
                           "-q:v", "2", str(frames / "%05d.jpg")])
    files = sorted(frames.glob("*.jpg"))
    log = events()
    times = {what: t for t, what in log}
    end = min(times["END"], len(files) / FPS)
    yeet = times["BOSS NOPE!"]
    print("events", [(round(t, 1), w) for t, w in log if w != "STEP"], "length", round(end, 1))

    snd = Soundtrack(end)
    snd.beat(bpm=100, start=times["SMALL NOPE!"], end=times.get("SMALL I have kids!!", end), gain=0.07)
    for t, what in log:
        for asset, pitch, volume in SOUNDS.get(what, []):
            snd.add(t, pitched(game_sound(asset), pitch), volume)
    snd.add(0.1, tone(600, 0.5, 6, end=1200), 0.25)

    def caption(c, lines, age):
        for k, (text, colour) in enumerate(lines):
            c.text(540, 250 + k * 110, text, 92 * back_out(age / 0.25), colour, 10, (10, 10, 20))

    white, yellow = (255, 255, 255), (255, 226, 60)
    captions = [  # from, to, lines
        (0.0, times["SMALL NOPE!"], [("finally...", white), ("DIAMONDS!", (90, 230, 255))]),
        (times["SMALL BIG BROTHER!!!"] + 1.4, times.get("LAND", yeet) + 0.9, [("uh oh.", white)]),
        (yeet, yeet + 1.2, [("NOPE!", (255, 80, 80))]),
        (yeet + 1.3, end, [("should IRON", yellow), ("run too?", yellow)]),
    ]

    def draw(t):
        img = Image.open(files[min(int(t * FPS), len(files) - 1)]).convert("RGB")
        c = Canvas(img.resize((2160, 3840)))
        for a, b, lines in captions:
            if a <= t < b:
                caption(c, lines, t - a)
        return c.frame()

    render("F_runaway_diamond_01", end, draw, snd, loop=0.15)


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if "--edit-only" not in sys.argv:
        capture()
    edit()
