"""Format C, more episodes: facts that follow from doubling.

usage: python3 knowledge.py [fold|penny]

fold:  0.1 mm x 2^n. n=14 1.64 m, n=23 839 m (Burj Khalifa 828 m),
       n=30 107 km (space starts at 100 km), n=42 439,805 km (Moon 384,400 km).
penny: day n is worth 2^(n-1) cents. Day 28 passes $1M, day 30 is $5,368,709.12.
"""
import math
import sys

from common import (Canvas, Soundtrack, back_out, chime, clamp, ease, gradient, mix, render,
                    tone)

INK = (12, 16, 30)
GOLD, CYAN, PINK, SOFT = (255, 214, 64), (70, 214, 240), (255, 98, 160), (190, 205, 240)
GREEN = (110, 235, 140)
BG = gradient((14, 24, 48), (6, 8, 18))

# ---------- paper folding ----------

GROUND = 1330
INTRO = 1.3
# last fold of the stage, reference height in metres, caption, duration
STAGES = [(7, 0.0128, "= a thick notebook", 1.9), (14, 1.6, "= a person", 2.1),
          (23, 828.0, "taller than the Burj Khalifa", 2.3), (30, 100e3, "= outer space", 2.3),
          (42, 384.4e6, "PAST THE MOON", 3.0)]
FOLD_END = INTRO + sum(s[3] for s in STAGES)
FOLD_TOTAL = FOLD_END + 1.8


def thickness(n):
    return 0.0001 * 2 ** n


def nice(m):
    if m < 0.01:
        return f"{m * 1000:.1f} mm"
    if m < 1:
        return f"{m * 100:.1f} cm"
    if m < 1000:
        return f"{m:,.1f} m" if m < 10 else f"{m:,.0f} m"
    return f"{m / 1000:,.0f} km"


def fold_state(t):
    """(folds, stage index, seconds into the stage, fold times)."""
    start, first = INTRO, 0
    for i, (last, _, _, dur) in enumerate(STAGES):
        if t < start + dur or i == len(STAGES) - 1:
            local = t - start
            steps = last - first
            done = int(clamp((local - 0.35) / (dur * 0.55)) * steps + 1e-6)
            return first + done, i, local
        start, first = start + dur, last
    raise AssertionError


def notebook(c, x, h):
    """A closed notebook seen from the side: its height is the thickness."""
    w = min(h * 0.65, 340)
    c.rect(x - w / 2, GROUND - h, x + w / 2, GROUND, CYAN, h * 0.08)
    c.rect(x - w / 2 + w * 0.08, GROUND - h * 0.86, x + w / 2, GROUND - h * 0.14, (240, 240, 250))
    for k in range(1, 9):
        y = GROUND - h * (0.14 + k * 0.08)
        c.line([(x - w * 0.4, y), (x + w / 2, y)], (180, 188, 210), max(1, h * 0.004))


def person(c, x, h):
    r = h * 0.11
    c.circle(x, GROUND - h + r, r, CYAN)
    c.rect(x - h * 0.13, GROUND - h + 2.1 * r, x + h * 0.13, GROUND - h * 0.38, CYAN, h * 0.1)
    for s in (-1, 1):
        c.rect(x + s * h * 0.07 - h * 0.045, GROUND - h * 0.44, x + s * h * 0.07 + h * 0.045,
               GROUND, CYAN, h * 0.04)


def tower(c, x, h):
    for k, (w, top) in enumerate(((0.17, 0.35), (0.12, 0.6), (0.075, 0.8), (0.035, 0.92))):
        c.rect(x - w * h / 2, GROUND - top * h, x + w * h / 2, GROUND,
               mix(CYAN, (255, 255, 255), k * 0.15))
    c.line([(x, GROUND - 0.9 * h), (x, GROUND - h)], CYAN, max(2, h * 0.008))


def space_line(c, h):
    y = GROUND - h
    for k in range(12):
        c.rect(40 + k * 85, y - 3, 95 + k * 85, y + 3, CYAN)
    c.text(1000, y - 34, "SPACE", 46, CYAN, anchor="rm")


def moon(c, x, h):
    y, r = GROUND - h, 80
    c.circle(x, y, r, (214, 218, 228))
    for dx, dy, s in ((-30, -18, 18), (24, 10, 24), (-8, 40, 12)):
        c.circle(x + dx, y + dy, s, (170, 176, 192))


def draw_fold(t):
    c = Canvas(BG)
    n, i, local = fold_state(max(t, INTRO))
    ref = STAGES[i][1]
    previous = STAGES[i - 1][1] if i else ref
    u = ease(local / 0.35)
    view = math.exp(math.log(previous) * (1 - u) + math.log(ref) * u)
    scale = 520 / view  # reference object is 520 px tall in its own stage

    for k in range(60):
        c.circle((k * 211) % 1080, (k * 367) % 1900, 2 + k % 3, (255, 255, 255, 60 if i > 2 else 0))
    c.rect(0, GROUND, 1080, GROUND + 6, SOFT)
    for j, (_, size, _, _) in enumerate(STAGES):
        h = size * scale
        if not 6 <= h <= 1400 or j > i:
            continue
        if j == 0:
            notebook(c, 730, h)
        elif j == 1:
            person(c, 760, h)
        elif j == 2:
            tower(c, 780, h)
        elif j == 3:
            space_line(c, h)
        else:
            moon(c, 760, h)
    h = max(3, thickness(n) * scale)
    top = GROUND - min(h, 1400)
    c.rect(200, top, 400, GROUND, (245, 245, 250), 6, GOLD, 5)
    for k in range(1, int(min(h, 1400) // 22)):
        c.line([(206, GROUND - k * 22), (394, GROUND - k * 22)], (190, 195, 215), 2)

    if t < INTRO:
        c.text(540, 260, "Fold paper 42 times.", 84, stroke=7, stroke_fill=INK)
        c.text(540, 390, "HOW THICK?", 130 * (1 + 0.06 * math.sin(t * 9)), GOLD, 9, INK)
        c.text(540, 1420, "(one sheet = 0.1 mm)", 48, SOFT, 5, INK)
    else:
        c.text(540, 250, f"FOLD {n}", 130, GOLD, 9, INK)
        c.text(540, 380, nice(thickness(n)), 104, stroke=8, stroke_fill=INK)
        if n == STAGES[i][0]:
            start = INTRO + sum(s[3] for s in STAGES[:i]) + 0.35 + STAGES[i][3] * 0.55
            pop = back_out((t - start) / 0.3)
            c.text(540, 500, STAGES[i][2], 66 * pop, PINK if i == 4 else CYAN, 7, INK)
    if t >= FOLD_END:
        c.rect(60, 1365, 1020, 1525, (20, 14, 40, 230), 36)
        c.text(540, 1415, "Paper can't really do this.", 46, SOFT)
        c.text(540, 1478, "How many folds can YOU do?", 52, GOLD)
    return c.frame()


def fold():
    snd = Soundtrack(FOLD_TOTAL)
    snd.beat(bpm=104, gain=0.1)
    previous, ding = 0, set()
    for f in range(int(FOLD_END * 120)):
        t = f / 120
        if t < INTRO:
            continue
        n, i, _ = fold_state(t)
        if n != previous:
            snd.add(t, tone(260 * 2 ** (n / 18), 0.1, 35), 0.45)
            previous = n
        if n == STAGES[i][0] and i not in ding:
            ding.add(i)
            snd.add(t, chime(), 0.8 if i < 4 else 1.2)
    render("C_fold_02", FOLD_TOTAL, draw_fold, snd)


# ---------- doubling penny ----------

P_INTRO = 2.0


def day_times():
    """When each of the 30 days lands: fast at first, slow once it gets close."""
    t, out = P_INTRO, []
    for day in range(1, 31):
        out.append(t)
        t += 0.2 if day < 20 else 0.42 if day < 27 else 0.9
    return out, t


DAYS, P_END = day_times()
P_TOTAL = P_END + 2.6


def money(cents):
    return f"${cents / 100:,.2f}"


def draw_penny(t):
    c = Canvas(BG)
    day = sum(d <= t for d in DAYS)
    cents = 2 ** (day - 1) if day else 0
    won = cents > 100_000_000
    if t < P_INTRO:
        c.text(540, 250, "Which do you pick?", 80, stroke=7, stroke_fill=INK)
        for k, (top, sub, colour) in enumerate((
                ("$1,000,000", "today", GREEN),
                ("1 PENNY", "doubled daily for 30 days", GOLD))):
            y = 560 + k * 420
            x = 540 + (1 - back_out((t - k * 0.25) / 0.4)) * 900
            c.rect(x - 450, y - 150, x + 450, y + 150, (255, 255, 255, 25), 40, colour, 7)
            c.text(x, y - 40, top, 130, colour, 8, INK)
            c.text(x, y + 80, sub, 52, SOFT, 5, INK)
        c.text(540, 770, "OR", 70 * (1 + 0.1 * math.sin(t * 8)), PINK, 6, INK)
        return c.frame()

    age = t - DAYS[day - 1]
    c.text(540, 210, f"DAY {day}", 80, SOFT, 6, INK)
    c.text(540, 340, money(cents), 140 * (1 + 0.08 * max(0, 1 - age / 0.12)),
           GREEN if won else GOLD, 10, INK)
    # race bar against the million
    c.rect(90, 440, 990, 500, (255, 255, 255, 30), 30)
    c.rect(90, 440, 90 + max(8, 900 * min(1, cents / 100_000_000)), 500,
           GREEN if won else GOLD, 30)
    c.text(990, 540, "$1,000,000", 36, SOFT, anchor="rm")
    for k in range(30):
        x, y = 100 + (k % 5) * 178, 590 + (k // 5) * 112
        c.rect(x, y, x + 166, y + 100, (255, 255, 255, 25), 18)
        if k < day:
            pop = back_out((t - DAYS[k]) / 0.2)
            c.circle(x + 83, y + 50, 40 * pop, (214, 132, 70) if k < 27 else GREEN, INK, 5)
            c.text(x + 83, y + 50, str(k + 1), 40 * pop, INK, 3, (255, 235, 200))
    if t >= P_END:
        c.rect(60, 1300, 1020, 1500, (20, 14, 40, 235), 36)
        c.text(540, 1360, "DAY 30 ALONE: 5x the million", 56, GREEN)
        c.text(540, 1445, "What did you pick? Comment!", 52, GOLD)
    elif day >= 28:
        c.text(540, 1400, "IT PASSED $1M!", 80, GREEN, 7, INK)
    elif day >= 20:
        c.text(540, 1400, "$1,000,000 still winning...", 62, PINK, 6, INK)
    return c.frame()


def penny():
    snd = Soundtrack(P_TOTAL)
    snd.beat(bpm=112, gain=0.09, end=P_END)
    snd.add(0, tone(300, 0.3, 10, end=900), 0.6)
    snd.add(0.25, tone(400, 0.3, 10, end=1100), 0.6)
    for k, t in enumerate(DAYS):
        f = 440 * 2 ** (k / 15)
        snd.add(t, tone(f, 0.16, 22), 0.5)
        snd.add(t, tone(f * 3, 0.08, 45), 0.2)
    snd.add(DAYS[27], chime(), 1.0)
    snd.add(P_END, chime((523, 659, 784, 1047, 1319, 1568), 0.07), 1.2)
    render("C_penny_03", P_TOTAL, draw_penny, snd)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else None
    if which in (None, "fold"):
        fold()
    if which in (None, "penny"):
        penny()
