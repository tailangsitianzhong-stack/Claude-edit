"""Format D: blobs smash every tile; each hit plays the next note; ends on 100%.

usage: python3 satisfy.py
"""
import math
import random

from common import (Canvas, Soundtrack, back_out, chime, clamp, gradient, mix, noise, render,
                    tone)
from survivor import INK, creature, hexagon

R, RINGS = 40, 5
CX, CY = 540, 950
LEFT, RIGHT, TOP, BOTTOM = 70, 1010, 480, 1430
SPEED, BALL, MAX_BALLS = 1150, 24, 18
DT = 1 / 240
CELLS = [(q, r) for q in range(-RINGS, RINGS + 1) for r in range(-RINGS, RINGS + 1)
         if abs(q + r) <= RINGS]
POS = [(CX + R * math.sqrt(3) * (q + r / 2), CY + R * 1.5 * r) for q, r in CELLS]
RING = [max(abs(q), abs(r), abs(q + r)) for q, r in CELLS]
COLOURS = [(255, 92, 92), (255, 166, 48), (255, 222, 60), (108, 214, 92), (86, 146, 255),
           (166, 108, 255)]
# gold tiles split the ball that hits them into three
GOLD = {i for i, c in enumerate(CELLS) if c in
        {(5, -2), (-5, 2), (2, 3), (-2, -3), (3, -3), (-3, 3), (0, 0)}}
NOTES = [523, 587, 659, 784, 880, 1047, 1175, 1319, 1568, 1760]


def simulate(seed):
    """Returns ball snapshots per 1/240 s step and (time, tile) breaks."""
    rng = random.Random(seed)
    a = rng.uniform(-2.0, -1.1)
    balls = [[540.0, 1390.0, math.cos(a) * SPEED, math.sin(a) * SPEED, 2]]
    alive = set(range(len(CELLS)))
    frames, breaks, t = [], [], 0.0
    while alive and t < 30:
        for b in list(balls):
            b[0] += b[2] * DT
            b[1] += b[3] * DT
            wall = False
            if not LEFT + BALL < b[0] < RIGHT - BALL:
                b[0] = clamp(b[0], LEFT + BALL, RIGHT - BALL)
                b[2], wall = -b[2], True
            if not TOP + BALL < b[1] < BOTTOM - BALL:
                b[1] = clamp(b[1], TOP + BALL, BOTTOM - BALL)
                b[3], wall = -b[3], True
            if wall and alive:  # nudge towards a remaining tile so it never stalls
                tx, ty = POS[min(alive, key=lambda i: math.dist(b[:2], POS[i]))]
                d = math.hypot(tx - b[0], ty - b[1]) or 1
                pull = 0.25 if len(alive) > 8 else 0.45
                vx = b[2] / SPEED * (1 - pull) + (tx - b[0]) / d * pull + rng.uniform(-.12, .12)
                vy = b[3] / SPEED * (1 - pull) + (ty - b[1]) / d * pull + rng.uniform(-.12, .12)
                n = math.hypot(vx, vy) or 1
                b[2], b[3] = vx / n * SPEED, vy / n * SPEED
            for i in alive:
                dx, dy = b[0] - POS[i][0], b[1] - POS[i][1]
                d = math.hypot(dx, dy)
                if d < BALL + R * 0.82:
                    nx, ny = dx / (d or 1), dy / (d or 1)
                    dot = b[2] * nx + b[3] * ny
                    if dot < 0:
                        b[2] -= 2 * dot * nx
                        b[3] -= 2 * dot * ny
                    alive.remove(i)
                    breaks.append((t, i))
                    if i in GOLD:
                        base = math.atan2(b[3], b[2])
                        for off in (-0.9, 0.9):
                            if len(balls) < MAX_BALLS:
                                balls.append([b[0], b[1], math.cos(base + off) * SPEED,
                                              math.sin(base + off) * SPEED,
                                              rng.randrange(8)])
                    break
        frames.append([(b[0], b[1], b[2], b[3], b[4]) for b in balls])
        t += DT
    return frames, breaks, not alive


def score(sim):
    """About 13 s, a short tense wait for the last tile, no long dry spells."""
    _, breaks, done = sim
    if not done:
        return -1e9
    times = [t for t, _ in breaks]
    last = times[-1] - times[-2]
    dry = max(b - a for a, b in zip([0] + times[:-1], times[:-1]))
    return -abs(times[-1] - 13) - abs(last - 1.3) * 3 - max(0, dry - 1.2) * 4


def mallet(f):
    out = tone(f, 0.22, 16)
    for partial, dur, decay, gain in ((4, 0.07, 55, 0.35), (2, 0.12, 30, 0.2)):
        x = tone(f * partial, dur, decay)
        out[:len(x)] += gain * x
    return out


def main():
    seed = max(range(250), key=lambda s: score(simulate(s)))
    frames, breaks, _ = simulate(seed)
    end = breaks[-1][0]
    total = end + 2.0
    print("seed", seed, "clear at", round(end, 2), "last gap", round(end - breaks[-2][0], 2))

    snd = Soundtrack(total)
    quiet = -1.0
    for k, (t, i) in enumerate(breaks):
        if t - quiet >= 0.045:  # one clear note at a time, climbing the scale
            snd.add(t, mallet(NOTES[k % len(NOTES)]), 0.5)
            quiet = t
        if i in GOLD:
            snd.add(t, tone(300, 0.3, 9, end=1500), 0.45)
    snd.add(end, noise(0.8, 5, smooth=6, seed=5), 0.5)
    snd.add(end + 0.05, chime((523, 659, 784, 1047, 1319, 1568), 0.07), 1.3)

    bg = gradient((24, 14, 52), (12, 40, 70))
    broke = {i: t for t, i in breaks}
    rng = random.Random(1)
    confetti = [(rng.uniform(0, 6.28), rng.uniform(300, 1500), rng.choice(COLOURS),
                 rng.uniform(8, 18)) for _ in range(160)]

    def draw(t):
        c = Canvas(bg)
        step = min(int(t / DT), len(frames) - 1)
        count = sum(b <= t for b, _ in breaks)
        done = t >= end

        c.rect(LEFT - 10, TOP - 10, RIGHT + 10, BOTTOM + 10, (255, 255, 255, 14), 40,
               (255, 255, 255, 60), 4)
        for i, (x, y) in enumerate(POS):
            colour = (255, 214, 64) if i in GOLD else COLOURS[RING[i] % len(COLOURS)]
            if i not in broke or broke[i] > t:
                c.poly(hexagon(x, y + 8, R - 3), mix(colour, INK, 0.5), INK, 4)
                c.poly(hexagon(x, y, R - 3), colour, INK, 4)
                if i in GOLD:
                    c.text(x, y, "x3", 32, INK)
                continue
            age = t - broke[i]
            if age < 0.45:  # shards burst outwards
                u = age / 0.45
                a = int(255 * (1 - u))
                if age < 0.08:
                    c.poly(hexagon(x, y, R + 6), (255, 255, 255, 230))
                for k in range(6):
                    ang = k * math.pi / 3 + i
                    d = 20 + 110 * u
                    c.circle(x + d * math.cos(ang), y + d * math.sin(ang) + 120 * u * u,
                             11 * (1 - u) + 2, (*colour, a))

        if not done:
            for k, (x, y, vx, vy, who) in enumerate(frames[step]):
                for j in range(1, 5):  # trail
                    px, py = frames[max(0, step - j * 5)][k][:2] if k < len(
                        frames[max(0, step - j * 5)]) else (x, y)
                    c.circle(px, py, BALL * (1 - j * 0.18), (255, 255, 255, 70 - j * 13))
                creature(c, x, y, BALL, who, look=(vx / SPEED, vy / SPEED), t=t)

        total_tiles = len(CELLS)
        percent = 100 * count // total_tiles
        left = total_tiles - count
        if not done:
            c.text(540, 210, "LAST ONE..." if left == 1 else "BREAK THEM ALL", 80,
                   (255, 236, 80), 8, INK)
            c.text(540, 320, f"{percent}%", 110, stroke=9, stroke_fill=INK)
        else:
            u = back_out((t - end) / 0.35)
            for ang, speed, colour, size in confetti:
                age = t - end
                x = CX + math.cos(ang) * speed * age
                y = CY + math.sin(ang) * speed * age + 700 * age * age
                c.rect(x, y, x + size, y + size * 1.6, colour, 3)
            c.text(540, 250, "100%", 190 * u, (255, 236, 80), 12, INK)
            c.text(540, CY, "PERFECT!", 170 * u, stroke=12, stroke_fill=INK)
        c.rect(110, 400, 970, 440, (255, 255, 255, 40), 20)
        c.rect(110, 400, 110 + 860 * count / total_tiles, 440, (110, 240, 150), 20)
        return c.frame()

    render("D_satisfy_01", total, draw, snd)


if __name__ == "__main__":
    main()
