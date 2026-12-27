"""Format E: a blob smashes down through thicker and thicker glass floors.

usage: python3 glass.py
"""
import math
import random

import numpy as np

from common import (FPS, SR, Canvas, Soundtrack, back_out, chime, clamp, ease, gradient, mix,
                    noise, render, tone)
from survivor import CAST, INK, creature

HITS = [1] * 6 + [2] * 5 + [3] * 4 + [6]   # hits needed per pane
LAST = len(HITS) - 1
GAP, X0, X1, SIZE = 330, 140, 940, 80
WHO = [c[0] for c in CAST].index("NIB")


def surface(k):
    return 900 + k * GAP


def timeline():
    """Motion segments (t0, t1, y0, y1, hop) and impacts (t, pane, hit number, x)."""
    rng = random.Random(7)
    segs, impacts = [(0.0, 0.3, surface(0) - 330, surface(0), 0)], []
    t, x = 0.3, 540
    for k, need in enumerate(HITS):
        for h in range(1, need + 1):
            impacts.append((t, k, h, x + rng.randint(-40, 40)))
            if h < need:  # bounce back up and come down again
                if k == LAST:  # wind up higher every time, then a long final leap
                    d, hop = (0.42 + 0.09 * h, 90 + 70 * h) if h < need - 1 else (1.4, 440)
                else:
                    d, hop = (0.34, 120) if need == 2 else (0.32, 110)
                segs.append((t, t + d, surface(k), surface(k), hop))
                t += d
        if k < LAST:
            d = 0.3 if need == 1 else 0.36
            segs.append((t, t + d, surface(k), surface(k + 1), 0))
            t += d
    segs.append((t, t + 0.7, surface(LAST), surface(LAST) + 560, 0))
    return segs, impacts, t


def shatter_sound(seed, big=1.0):
    """High-passed noise burst plus a shower of short glassy pings."""
    rng = random.Random(seed)
    x = noise(0.45 * big, 11 / big, seed=seed)
    x = x - np.convolve(x, np.ones(6) / 6, mode="same")
    out = np.zeros(int(SR * 1.2 * big))
    out[:len(x)] += x
    for _ in range(int(16 * big)):
        ping = tone(rng.uniform(2200, 6800), rng.uniform(0.06, 0.22), rng.uniform(18, 40))
        a = int(rng.uniform(0, 0.35 * big) * SR)
        out[a:a + len(ping)] += ping * rng.uniform(0.1, 0.35)
    return out


def crack_sound(seed):
    x = noise(0.09, 45, seed=seed)
    x = x - np.convolve(x, np.ones(4) / 4, mode="same")
    ping = tone(2600 + 160 * (seed % 7), 0.18, 22)
    x = np.pad(x, (0, len(ping) - len(x)))
    return x + 0.4 * ping


def make_shards(k):
    """Triangles covering the pane, each with its own velocity and spin."""
    rng = random.Random(100 + k)
    cols = 11
    xs = [X0 + (X1 - X0) * i / cols for i in range(cols + 1)]
    rows = [[(x + (rng.uniform(-22, 22) if 0 < i < cols else 0), y)
             for i, x in enumerate(xs)] for y in (-48, 4, 56)]
    out = []
    for top, bottom in ((rows[0], rows[1]), (rows[1], rows[2])):
        for i in range(cols):
            a, b, c, d = top[i], top[i + 1], bottom[i + 1], bottom[i]
            for tri in ((a, b, c), (a, c, d)):
                mx, my = sum(p[0] for p in tri) / 3, sum(p[1] for p in tri) / 3
                out.append(([(p[0] - mx, p[1] - my) for p in tri], mx, my,
                            (mx - 540) * rng.uniform(1.0, 2.2), rng.uniform(-420, 260),
                            rng.uniform(-7, 7)))
    return out


def main():
    segs, impacts, end = timeline()
    total = end + 2.4
    print("final smash at", round(end, 2), "duration", round(total, 1))
    broken = {k: t for t, k, h, _ in impacts if h == HITS[k]}
    shards = {k: make_shards(k) for k in range(len(HITS))}

    def blob(t):
        """y of the blob's feet and how squashed it is."""
        squash = 0.0
        for t_hit, *_ in impacts:
            if 0 <= t - t_hit < 0.1:
                squash = 1 - (t - t_hit) / 0.1
        for t0, t1, y0, y1, hop in segs:
            if t0 <= t < t1:
                u = (t - t0) / (t1 - t0)
                if hop:
                    return y0 - hop * 4 * u * (1 - u), squash
                return y0 + (y1 - y0) * u ** 1.5, squash - 0.35 * u
        return segs[-1][3], squash

    cams, cam = [], None
    for i in range(int(total * FPS) + 1):
        y, _ = blob(i / FPS)
        target = max(y, surface(0)) - 980
        if (i / FPS) < end:  # hold still on small bounces, follow real falls
            done = sum(b <= i / FPS for b in broken.values())
            target = surface(min(done, LAST)) - 1000
        cam = target if cam is None else cam + (target - cam) * 0.22
        cams.append(cam)

    snd = Soundtrack(total)
    for n, (t, k, h, _) in enumerate(impacts):
        snd.add(t, tone(150, 0.12, 28, end=60), 0.5)
        if h == HITS[k]:
            big = 2.2 if k == LAST else 1 + 0.12 * HITS[k]
            snd.add(t, shatter_sound(n, big), 1.0 if k == LAST else 0.7)
        else:
            snd.add(t, crack_sound(n), 0.6)
    snd.add(end, tone(90, 0.9, 4, end=35), 1.0)
    snd.add(end + 0.55, chime((659, 784, 988, 1319, 1568), 0.08), 0.9)

    bg = gradient((10, 26, 52), (4, 8, 22))
    rng = random.Random(3)
    confetti = [(rng.uniform(80, 1000), rng.uniform(-900, 0), rng.uniform(500, 900),
                 rng.choice([c[1] for c in CAST]), rng.uniform(10, 20)) for _ in range(150)]

    def pane(c, k, sy, t):
        thick = {1: 20, 2: 34, 3: 52, 6: 100}[HITS[k]]
        gold = k == LAST
        tint = (255, 214, 90) if gold else mix((150, 225, 255), (190, 170, 255), k / LAST)
        for x in (X0 - 40, X1 + 8):  # holders
            c.rect(x, sy - 50, x + 32, sy + 60 + thick, (70, 84, 120), 8, INK, 4)
        top = [(X0 + 34, sy - 48), (X1 - 34, sy - 48), (X1, sy + 56), (X0, sy + 56)]
        c.poly(top, (*tint, 90), (*tint, 255), 4)
        c.rect(X0, sy + 56, X1, sy + 56 + thick, (*tint, 150), 4, (255, 255, 255, 220), 3)
        for x in (260, 330, 700):  # reflections
            c.line([(x + 50, sy - 34), (x, sy + 42)], (255, 255, 255, 80), 12 if x != 330 else 5)
        for t_hit, p, h, ix in impacts:
            if p != k or t_hit > t:
                continue
            r = random.Random(k * 31 + h)
            reach = 130 + 90 * h
            for spoke in range(7 + h):
                ang = spoke * 6.283 / (7 + h) + r.uniform(-0.3, 0.3)
                pts = [(ix, sy)]
                for j in range(1, 5):
                    d = reach * j / 4
                    a = ang + r.uniform(-0.22, 0.22)
                    pts.append((clamp(ix + d * math.cos(a), X0 + 30, X1 - 30),
                                clamp(sy + d * math.sin(a) * 0.34, sy - 46, sy + 54)))
                c.line(pts, (255, 255, 255, 235), 4)
            c.line([(ix - 14, sy + 56), (ix + r.randint(-30, 30), sy + 56 + thick)],
                   (255, 255, 255, 220), 4)

    def draw(t):
        c = Canvas(bg)
        cam = cams[min(int(t * FPS), len(cams) - 1)]
        shake = 0.0
        for t_hit, k, h, _ in impacts:
            age = t - t_hit
            if 0 <= age < 0.22:
                power = 30 if k == LAST and h == HITS[k] else 7 + 2 * HITS[k]
                shake = max(shake, power * (1 - age / 0.22))
        ox, oy = math.sin(t * 97) * shake, math.cos(t * 83) * shake

        for k in range(40):  # background shaft lines give a sense of falling
            y = (k * 173 - cam * 0.4) % 2100 - 90
            x = 40 + (k * 389) % 1000
            c.line([(x, y), (x, y + 60 + k % 5 * 30)], (110, 150, 210, 40), 6)

        for k in range(len(HITS)):
            sy = surface(k) - cam + oy
            if k in broken and t >= broken[k]:
                continue
            if -150 < sy < 2050:
                pane(c, k, sy, t)

        y, squash = blob(t)
        sy = y - cam + oy
        if t > end + 0.7:
            sy -= abs(math.sin((t - end - 0.7) * 8)) * 70
        creature(c, 540 + ox, sy - SIZE * (1 - 0.2 * squash), SIZE, WHO, squash,
                 (0, 0.2 if t > end else 1), t=t)

        for k, t0 in broken.items():
            age = t - t0
            life = 1.4 if k == LAST else 0.75
            if not 0 <= age < life:
                continue
            alpha = int(235 * (1 - age / life))
            py = surface(k) - cam + oy
            for tri, mx, my, vx, vy, spin in shards[k]:
                px, qy = mx + vx * age, py + my + vy * age + 1500 * age * age
                ca, sa = math.cos(spin * age), math.sin(spin * age)
                pts = [(px + a * ca - b * sa, qy + a * sa + b * ca) for a, b in tri]
                tint = (255, 222, 120) if k == LAST else (185, 232, 255)
                c.poly(pts, (*tint, alpha), (255, 255, 255, alpha), 2)
            if age < 0.09:
                c.rect(0, 0, 1080, 1920, (255, 255, 255, 110 if k == LAST else 45))

        count = sum(b <= t for b in broken.values())
        if t < end:
            last_one = count == LAST
            c.text(540, 220, "THE LAST ONE..." if last_one else "CAN NIB BREAK ALL?", 72,
                   (255, 214, 90) if last_one else (255, 236, 80), 8, INK)
            c.text(540, 345, f"{count} / {len(HITS)}", 130, stroke=10, stroke_fill=INK)
        else:
            u = back_out((t - end - 0.1) / 0.35) if t > end + 0.1 else 0
            for x, y0, speed, colour, size in confetti:
                y = y0 + speed * (t - end) * 1.3
                c.rect(x + 20 * math.sin(y / 60), y, x + 20 * math.sin(y / 60) + size,
                       y + size * 1.6, colour, 3)
            c.text(540, 260, f"{len(HITS)} / {len(HITS)}", 150, (255, 236, 80), 11, INK)
            c.text(540, 460, "SMASHED!", 180 * u, stroke=12, stroke_fill=INK)
        return c.frame()

    render("E_glass_01", total, draw, snd)


if __name__ == "__main__":
    main()
