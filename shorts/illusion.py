"""Format B: three perception challenges, the last one with a twist."""
import math

from common import (Canvas, Soundtrack, back_out, chime, clamp, ease, gradient, mix,
                    render, tone)

INK = (16, 18, 28)
ROUND = 5.0      # seconds per round
REVEAL = 2.7     # reveal starts this long into a round
TOTAL = ROUND * 3 + 0.4
BG = gradient((22, 30, 52), (10, 12, 22))
ORANGE = (255, 140, 40)


def ebbinghaus(c, u):
    """u: 0 = illusion, 1 = revealed. The dots never change size or leave their rings."""
    for cx, n, sr, dist in ((330, 6, 98, 200), (790, 9, 30, 112)):
        for k in range(n):
            a = 2 * math.pi * k / n
            c.circle(cx + dist * math.cos(a), 900 + dist * math.sin(a), sr, (120, 150, 210))
        c.circle(cx, 900, 70, ORANGE)
    if u > 0:  # carry an outline of the left dot over to the right one
        x = 330 + 460 * ease(u * 1.4)
        c.circle(x, 900 - 150 * math.sin(math.pi * clamp(u * 1.4)), 73,
                 outline=(255, 255, 255), width=8)


def contrast(c, u):
    u = ease(u)
    steps = 240
    for i in range(steps):
        x0 = 60 + i * 960 / steps
        shade = int(25 + 210 * i / (steps - 1))
        c.rect(x0, 640, x0 + 960 / steps + 1, 1180, mix((shade,) * 3, (22, 28, 46), u))
    c.rect(170, 850, 910, 970, (128, 128, 128))
    for x, name in ((240, "A"), (840, "B")):
        c.text(x, 1060, name, 90, (255, 220, 60), 7, INK)


def muller(c, u):
    u = ease(u * 1.3)
    top, bot = 370, 340  # half lengths: the top line really is longer
    fin = (110, 200, 255, int(255 * (1 - u)))
    for y, half, sgn in ((780, top, -1), (1060, bot, 1)):
        c.line([(540 - half, y), (540 + half, y)], (255, 255, 255), 14)
        for end, inward in ((540 - half, 1), (540 + half, -1)):
            # top: arrowheads (looks short). bottom: tails (looks long).
            dx = 90 * inward * (-sgn)
            for dy in (-72, 72):
                c.line([(end, y), (end + dx, y + dy)], fin, 14)
    if u > 0.5:
        a = int(255 * ease((u - 0.5) * 2))
        for x in (540 - bot, 540 + bot):
            c.line([(x, 700), (x, 1140)], (255, 210, 60, a), 6)
        for x0, x1 in ((540 - top, 540 - bot), (540 + bot, 540 + top)):
            c.line([(x0, 780), (x1, 780)], (255, 80, 80, a), 20)


ROUNDS = [
    (muller, "Which line", "is LONGER?", "THE TOP ONE!", (255, 110, 110)),
    (ebbinghaus, "Which orange dot", "is BIGGER?", "SAME SIZE!", (120, 240, 140)),
    (contrast, "Which end of the bar", "is DARKER?", "NEITHER! SAME GRAY", (120, 240, 140)),
]


def draw(t):
    c = Canvas(BG)
    i = min(int(t // ROUND), 2)
    local = t - i * ROUND
    scene, q1, q2, answer, colour = ROUNDS[i]
    scene(c, clamp((local - REVEAL) / 1.0))
    c.text(540, 240, f"ROUND {i + 1} / 3", 46, (150, 170, 220))
    c.text(540, 340, q1, 84, stroke=6, stroke_fill=INK)
    c.text(540, 445, q2, 108, (255, 220, 60), 6, INK)
    if local < REVEAL:
        left = REVEAL - local
        c.rect(140, 1300, 940, 1332, (255, 255, 255, 40), 16)
        c.rect(140, 1300, 140 + 800 * left / REVEAL, 1332, (255, 220, 60), 16)
        c.text(540, 1420, str(int(left / REVEAL * 3) + 1), 120)
    elif local > REVEAL + 0.7:
        c.text(540, 1340, answer, 100 * back_out((local - REVEAL - 0.7) / 0.3), colour, 8, INK)
        if i == 2:
            c.text(540, 1460, "Your score? 0 · 1 · 2 · 3", 56, (255, 220, 60), 6, INK)
    return c.frame()


def main():
    snd = Soundtrack(TOTAL)
    snd.beat(bpm=96, gain=0.09)
    for i in range(3):
        base = i * ROUND
        snd.add(base, tone(300, 0.25, 12, end=900), 0.5)
        for k in range(3):
            snd.add(base + REVEAL * k / 3, tone(880, 0.09, 40), 0.55)
        snd.add(base + REVEAL, tone(200, 0.8, 4, end=800), 0.35)
        snd.add(base + REVEAL + 0.7, chime(), 0.8)
    render("B_illusion_01", TOTAL, draw, snd)


if __name__ == "__main__":
    main()
