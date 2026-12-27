"""Format A: original creatures hop on a crumbling hex floor until one survives.

usage: python3 survivor.py [episode]
The episode number picks the season episode and seeds the simulation.
"""
import math
import random
import sys

from common import (Canvas, Soundtrack, W, H, back_out, chime, clamp, ease,
                    gradient, mix, noise, render, tone)

CAST = [  # name, colour, head feature
    ("PIP", (255, 92, 92), "antenna"), ("MO", (255, 166, 48), "horns"),
    ("ZUZU", (255, 222, 60), "tuft"), ("BEAN", (108, 214, 92), "sprout"),
    ("NIB", (60, 208, 210), "ears"), ("TOTO", (86, 146, 255), "fin"),
    ("RUE", (166, 108, 255), "curl"), ("KIKI", (255, 118, 196), "bow"),
]
RINGS, R = 4, 58
CX, CY = 540, 990
START = 0.15
DIRS = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]
INK = (24, 18, 38)


def pos(cell):
    q, r = cell
    return CX + R * math.sqrt(3) * (q + r / 2), CY + R * 1.5 * r


CELLS = [(q, r) for q in range(-RINGS, RINGS + 1) for r in range(-RINGS, RINGS + 1)
         if abs(q + r) <= RINGS]


def simulate(seed):
    """Returns hops [(t0, t1, who, from, to)], tile hits, and eliminations."""
    rng = random.Random(seed)
    start = [(3, 0), (3, -3), (0, -3), (-3, 0), (-3, 3), (0, 3), (1, -1), (-1, 1)]
    rng.shuffle(start)
    at = {i: start[i] for i in range(8)}
    # some tiles start cracked, so the rule is visible from the first frame
    health = {c: 1 if rng.random() < 0.2 and c not in start else 2 for c in CELLS}
    initial = dict(health)
    ready = {i: START + rng.uniform(0, 0.2) for i in at}
    hops, hits, outs = [], [], []
    t, dt = START, 1 / 60
    while len(at) > 1 and t < 45:
        order = list(at)
        rng.shuffle(order)
        for i in order:
            if i not in at or t < ready[i] or len(at) == 1:
                continue
            here = at[i]
            taken = set(at.values())
            opts = [(here[0] + a, here[1] + b) for a, b in DIRS]
            opts = [c for c in opts if health.get(c, 0) > 0 and c not in taken]
            if not opts:
                # nowhere to go: the tile itself breaks and takes the creature with it
                health[here] = 0
                hits.append((t, here, 0))
                outs.append((t + 0.2, i, here))
                del at[i]
                continue
            health[here] -= 1
            hits.append((t + 0.12, here, health[here]))
            # prefer roomy tiles, with enough randomness to make mistakes
            def room(c):
                return sum(health.get((c[0] + a, c[1] + b), 0) > 0 for a, b in DIRS)
            to = max(opts, key=lambda c: room(c) + rng.uniform(0, 5))
            period = max(0.34, 0.62 - 0.012 * (t - START))
            hops.append((t, t + period * 0.75, i, here, to))
            at[i] = to
            ready[i] = t + period * rng.uniform(0.92, 1.12)
        t += dt
    winner = next(iter(at)) if len(at) == 1 else None
    return start, hops, hits, outs, winner, initial


def score(sim, banned=None):
    """Higher is better viewing: early first fall, steady drama, a close final duel."""
    _, hops, _, outs, winner, _ = sim
    if winner is None or len(outs) != 7 or winner == banned:
        return -1e9
    times = [t for t, _, _ in outs]
    gaps = [b - a for a, b in zip([START] + times, times)]
    end, duel = times[-1], times[-1] - times[-2]
    last = [h for h in hops if h[2] == winner and h[0] < end]
    apart = math.dist(pos(last[-1][4]), pos(outs[-1][2])) if last else 999
    return (-abs(end - 14) - max(0, gaps[0] - 3.2) * 5 - max(0, max(gaps[1:]) - 3.2) * 3
            - abs(duel - 2.8) * 1.5 - sum(g < 0.25 for g in gaps) - apart / 120)


def pick(episode):
    """Seed and simulation for an episode; the previous winner cannot win again."""
    banned, winners = None, []
    for ep in range(1, episode + 1):
        seed = max(range(ep * 1000, ep * 1000 + 800), key=lambda s: score(simulate(s), banned))
        sim = simulate(seed)
        banned = sim[4]
        winners.append(banned)
    return seed, sim, winners[:-1]


def creature(c, x, y, size, idx, squash=0.0, look=(0, 0), dead=False, t=0.0):
    name, col, feat = CAST[idx]
    if dead:
        col = (96, 90, 110)
    rx, ry = size * (1 + 0.22 * squash), size * (1 - 0.2 * squash)
    top = y - ry
    s = size
    dark = mix(col, INK, 0.45)
    if feat == "antenna":
        sway = math.sin(t * 7) * s * 0.18
        c.line([(x, top + 4), (x + sway, top - s * 0.55)], INK, s * 0.11)
        c.circle(x + sway, top - s * 0.6, s * 0.2, col, INK, s * 0.09)
    elif feat in ("horns", "ears"):
        for sgn in (-1, 1):
            if feat == "horns":
                c.poly([(x + sgn * s * 0.75, top + s * 0.55), (x + sgn * s * 0.72, top - s * 0.4),
                        (x + sgn * s * 0.2, top + s * 0.2)], dark, INK, s * 0.09)
            else:
                c.ellipse(x + sgn * s * 0.55, top - s * 0.1, s * 0.27, s * 0.55, col, INK, s * 0.09)
    elif feat == "tuft":
        for k in (-1, 0, 1):
            c.line([(x, top + 6), (x + k * s * 0.42, top - s * 0.45)], INK, s * 0.14)
    elif feat == "sprout":
        c.line([(x, top + 4), (x, top - s * 0.4)], INK, s * 0.11)
        for sgn in (-1, 1):
            c.ellipse(x + sgn * s * 0.3, top - s * 0.48, s * 0.3, s * 0.17,
                      (80, 190, 70) if not dead else col, INK, s * 0.07)
    elif feat == "fin":
        c.poly([(x - s * 0.35, top + s * 0.3), (x + s * 0.15, top - s * 0.6),
                (x + s * 0.4, top + s * 0.3)], dark, INK, s * 0.09)
    elif feat == "curl":
        pts = [(x + math.cos(a / 3) * s * (0.42 - a * 0.022),
                top - s * 0.25 + math.sin(a / 3) * s * (0.42 - a * 0.022)) for a in range(5, 18)]
        c.line([(x, top + 5)] + pts, INK, s * 0.12)
    c.ellipse(x, y, rx, ry, col, INK, s * 0.11)
    if feat == "bow":
        for sgn in (-1, 1):
            c.poly([(x, top + s * 0.1), (x + sgn * s * 0.55, top - s * 0.3),
                    (x + sgn * s * 0.55, top + s * 0.4)], (255, 60, 110) if not dead else dark,
                   INK, s * 0.08)
    for sgn in (-1, 1):
        ex, ey = x + sgn * rx * 0.38, y - ry * 0.12
        if dead:
            for a in (-1, 1):
                c.line([(ex - s * 0.17, ey - a * s * 0.17), (ex + s * 0.17, ey + a * s * 0.17)],
                       INK, s * 0.11)
        else:
            c.circle(ex, ey, s * 0.27, (255, 255, 255), INK, s * 0.06)
            c.circle(ex + look[0] * s * 0.11, ey + look[1] * s * 0.11, s * 0.14, INK)
    c.ellipse(x, y + ry * 0.42, s * 0.2, s * 0.1 + s * 0.08 * squash, INK)


def hexagon(x, y, r):
    return [(x + r * math.sin(math.pi / 3 * k), y - r * math.cos(math.pi / 3 * k)) for k in range(6)]


def main(episode):
    seed, (start, hops, hits, outs, winner, initial), past = pick(episode)
    end = outs[-1][0]
    slow0, slow1 = end - 0.45, end + 0.15  # played at half speed

    def sim_time(t):
        if t < slow0:
            return t
        if t < slow0 + 2 * (slow1 - slow0):
            return slow0 + (t - slow0) / 2
        return t - (slow1 - slow0)

    def real_time(s):
        if s < slow0:
            return s
        return slow0 + 2 * (s - slow0) if s < slow1 else s + (slow1 - slow0)

    total = real_time(end) + 2.0
    wname, wcol, _ = CAST[winner]
    print("seed", seed, "winner", wname, "duration", round(total, 1),
          "outs", [(round(t, 1), CAST[i][0]) for t, i, _ in outs])
    for t, _, cell in outs:  # nobody may fall while their tile is still there
        assert any(c == cell and hp == 0 and abs(t - 0.2 - h) < 1e-6 for h, c, hp in hits)

    bg = gradient((28, 16, 54), (120, 26, 30))
    out_at = {i: (t, cell) for t, i, cell in outs}
    by_who = {i: [h for h in hops if h[2] == i] for i in range(8)}
    by_cell = {}
    for t, cell, hp in hits:
        by_cell.setdefault(cell, []).append((t, hp))

    snd = Soundtrack(total)
    snd.beat(end=real_time(end))
    for t0, _, i, _, _ in hops:
        snd.add(real_time(t0), tone(300 + i * 45, 0.07, 45, end=520 + i * 60), 0.12)
    for k, (t, _, hp) in enumerate(hits):
        if hp == 0:
            snd.add(real_time(t + 0.2), noise(0.22, 16, smooth=18, seed=k), 0.16)
    for k, (t, _, _) in enumerate(outs):
        snd.add(real_time(t), tone(700, 0.6, 5, end=90), 0.7)
        snd.add(real_time(t) + 0.45, noise(0.5, 8, smooth=40, seed=900 + k), 0.6)
    snd.add(real_time(end) + 0.25, chime(), 1.0)

    def state(i, t):
        """x, y, squash, look, jump height for a living creature."""
        done = None
        for h in by_who[i]:
            if h[0] > t:
                break
            done = h
        if done is None:
            x, y = pos(start[i])
            return x, y, 0.15 * math.sin(t * 9 + i), (0, 0.3), 0
        t0, t1, _, a, b = done
        u = clamp((t - t0) / (t1 - t0))
        (ax, ay), (bx, by) = pos(a), pos(b)
        x, y = ax + (bx - ax) * u, ay + (by - ay) * u
        jump = math.sin(math.pi * u) * 52
        squash = -0.6 * math.sin(math.pi * u) if u < 1 else max(0, 1 - (t - t1) / 0.12)
        d = math.hypot(bx - ax, by - ay) or 1
        return x, y, squash, ((bx - ax) / d, (by - ay) / d), jump

    def camera(t):
        """Zoom towards the last two once the final duel starts."""
        u = ease((t - outs[-2][0]) / 0.8)
        if u <= 0:
            return 1, CX, CY
        a, b = state(winner, min(t, end)), state(outs[-1][1], min(t, end))
        fx, fy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        return 1 + 0.22 * u, CX + (fx - CX) * 0.6 * u, CY + (fy - CY) * 0.6 * u

    def draw(real):
        t = sim_time(real)
        c = Canvas(bg)
        z, fx, fy = camera(t)

        def view(x, y):
            return CX + (x - fx) * z, CY + (y - fy) * z

        for k in range(46):  # lava sparks
            x = (k * 197) % W + math.sin(t + k) * 20
            y = H - ((t * (40 + k % 7 * 14) + k * 131) % 1400)
            c.circle(x, y, 4 + k % 5 * 3, (255, 130 + k % 4 * 25, 40, 60))

        # fallen creatures are drawn under the floor so they drop into the hole
        for i, (to, cell) in out_at.items():
            age = t - to
            if 0 <= age < 0.9:
                x, y = view(*pos(cell))
                creature(c, x + math.sin(age * 30) * 8, y - 20 + 90 * age + 500 * age * age,
                         42 * z * (1 - age * 0.6), i, dead=True)

        for cell in sorted(CELLS, key=lambda c_: pos(c_)[1]):
            x, y = view(*pos(cell))
            events = [e for e in by_cell.get(cell, []) if e[0] <= t]
            hp = events[-1][1] if events else initial[cell]
            r = (R - 3) * z
            if hp == 0:
                age = t - events[-1][0]
                if age > 0.75:
                    continue
                if age < 0.2:
                    c.poly(hexagon(x + math.sin(age * 90) * 4, y, r), (255, 74, 40), INK, 4)
                else:
                    u = (age - 0.2) / 0.55
                    c.poly(hexagon(x, y + 190 * u * u, r * (1 - 0.6 * u)),
                           (255, 74, 40, int(255 * (1 - u))))
                continue
            top = (222, 214, 244) if hp == 2 else (255, 184, 92)
            c.poly(hexagon(x, y + 13 * z, r), mix(top, INK, 0.55), INK, 4)
            c.poly(hexagon(x, y, r), top, INK, 4)
            if hp == 1:
                for crack in ([(-33, -13), (-7, 2), (-16, 20), (9, 33)], [(-7, 2), (29, -16)]):
                    c.line([(x + a * z, y + b * z) for a, b in crack], (150, 66, 30), 4)

        alive = [i for i in range(8) if i not in out_at or t < out_at[i][0]]
        for i in sorted(alive, key=lambda i_: state(i_, t)[1]):
            x, y, sq, look, jump = state(i, t)
            if t > end:
                jump = abs(math.sin((t - end) * 7)) * 60
                look = (0, 0)
            x, y = view(x, y)
            c.ellipse(x, y + 20 * z, 38 * z, 13 * z, (0, 0, 0, 80))
            creature(c, x, y - (22 + jump) * z, 42 * z, i, sq, look, t=t)

        for i, (to, cell) in out_at.items():
            age = t - to
            if 0.3 <= age < 1.1:
                x, y = view(*pos(cell))
                u = (age - 0.3) / 0.8
                c.circle(x, y + 40, 20 + 120 * u, outline=(255, 170, 60, int(255 * (1 - u))), width=10)

        # header (drawn last so the zoomed floor never covers it)
        c.text(540, 150, f"SEASON 1  ·  EPISODE {episode}", 36, (255, 255, 255, 190), 4, INK)
        left = 8 - sum(t >= o[0] for o in outs)
        recent = [(k, o) for k, o in enumerate(outs) if 0 <= t - o[0] < 0.9]
        if t >= end:
            u = back_out((t - end) / 0.4)
            c.rect(60, 180, 1020, 370, (20, 12, 34, int(230 * ease((t - end) / 0.3))), 40)
            c.text(540, 245, f"{wname} WINS!", 110 * u, wcol, 9, INK)
            c.text(540, 330, f"Who wins EP {episode + 1}? Comment!", 44, (255, 236, 80), 5, INK)
        else:
            if t < 2.0:
                c.text(540, 235, "PICK ONE.", 118, (255, 236, 80), 10, INK)
            else:
                c.text(540, 235, "FINAL 2!" if left == 2 else f"{left} LEFT", 118,
                       (255, 236, 80), 10, INK)
            if recent:
                k, (to, i, _) = recent[-1]
                c.text(540, 335, f"{CAST[i][0]} IS OUT!", 62 * back_out((t - to) / 0.25),
                       CAST[i][1], 8, INK)
            else:
                c.text(540, 335, "ONLY 1 SURVIVES", 56, stroke=7, stroke_fill=INK)
        for i in range(8):
            x = 120 + i * 120
            gone = i in out_at and t >= out_at[i][0]
            c.circle(x, 450, 54, (255, 255, 255, 50))
            creature(c, x, 456, 30, i, dead=gone, t=t)
            label = f"#{8 - [o[1] for o in outs].index(i)}" if gone else CAST[i][0]
            c.text(x, 522, label, 28, (170, 160, 190) if gone else (255, 255, 255), 4, INK)
            for w in range(past.count(i)):  # season wins so far
                c.circle(x - 30 + w * 20, 398, 8, (255, 214, 60), INK, 3)
        return c.frame()

    render(f"A_survivor_ep{episode:02d}", total, draw, snd)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
