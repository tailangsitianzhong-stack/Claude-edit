"""Format B: three perception challenges, the last one with a twist."""
from common import Canvas, Soundtrack, back_out, chime, ease, gradient, mix, render, tone

INK = (16, 18, 28)
ROUND = 7.0      # seconds per round
REVEAL = 3.4     # reveal starts this long into a round
TOTAL = ROUND * 3 + 2.0
BG = gradient((22, 30, 52), (10, 12, 22))


def ebbinghaus(c, u):
    """u: 0 = illusion, 1 = revealed."""
    import math
    orange = (255, 140, 40)
    spread, away = ease(u * 1.6), ease(u * 2)
    for cx, cy, n, sr, dist in ((300, 900, 6, 98, 215), (790, 900, 9, 30, 112)):
        for k in range(n):
            a = 2 * math.pi * k / n
            d = dist + 500 * away
            c.circle(cx + d * math.cos(a), cy + d * math.sin(a), sr,
                     (120, 150, 210, int(255 * (1 - away))))
    lx, rx = 300 + 165 * spread, 790 - 165 * spread
    ly = ry = 900
    for x, y in ((lx, ly), (rx, ry)):
        c.circle(x, y, 70, orange)
    if u > 0.75:
        for y in (830, 970):
            c.line([(330, y), (760, y)], (255, 255, 255, int(255 * ease((u - 0.75) * 4))), 6)


def contrast(c, u):
    u = ease(u)
    flat = (128, 128, 128)
    steps = 240
    for i in range(steps):
        x0 = 60 + i * 960 / steps
        shade = int(25 + 210 * i / (steps - 1))
        c.rect(x0, 640, x0 + 960 / steps + 1, 1180, mix((shade,) * 3, (22, 28, 46), u))
    c.rect(170, 850, 910, 970, flat)


def muller(c, u):
    u = ease(u * 1.3)
    top, bot = 430, 400  # half lengths: the top line really is longer
    fin = (110, 200, 255, int(255 * (1 - u)))
    for y, half, sgn in ((780, top, -1), (1060, bot, 1)):
        c.line([(540 - half, y), (540 + half, y)], (255, 255, 255), 14)
        for end, inward in ((540 - half, 1), (540 + half, -1)):
            # top: arrowheads (looks short). bottom: tails (looks long).
            dx = 100 * inward * (-sgn)
            for dy in (-80, 80):
                c.line([(end, y), (end + dx, y + dy)], fin, 14)
    if u > 0.6:
        a = int(255 * ease((u - 0.6) * 2.5))
        for x in (540 - bot, 540 + bot):
            c.line([(x, 700), (x, 1140)], (255, 210, 60, a), 6)
        for x0, x1 in ((540 - top, 540 - bot), (540 + bot, 540 + top)):
            c.line([(x0, 780), (x1, 780)], (255, 80, 80, a), 18)


ROUNDS = [
    (ebbinghaus, "Which orange dot", "is BIGGER?", "SAME SIZE!", (120, 240, 140)),
    (contrast, "Is the middle bar", "ONE color?", "YES. ONE GRAY!", (120, 240, 140)),
    (muller, "Which line", "is LONGER?", "THE TOP ONE! GOTCHA", (255, 110, 110)),
]


def draw(t):
    c = Canvas(BG)
    i = min(int(t // ROUND), 2)
    local = t - i * ROUND
    if t >= ROUND * 3:
        c.text(540, 800, "HOW MANY", 140, stroke=8, stroke_fill=INK)
        c.text(540, 950, "DID YOU GET?", 120, stroke=8, stroke_fill=INK)
        c.text(540, 1170, "0 · 1 · 2 · 3", 130 * back_out((t - ROUND * 3) / 0.4), (255, 220, 60))
        return c.frame()
    scene, q1, q2, answer, colour = ROUNDS[i]
    u = max(0.0, (local - REVEAL) / 1.5)
    scene(c, min(u, 1.0))
    c.text(540, 240, f"ROUND {i + 1} / 3" + ("  ·  HARD" if i == 2 else ""), 46, (150, 170, 220))
    c.text(540, 340, q1, 84, stroke=6, stroke_fill=INK)
    c.text(540, 445, q2, 108, (255, 220, 60), 6, INK)
    if local < REVEAL:
        left = REVEAL - local
        c.rect(140, 1360, 940, 1392, (255, 255, 255, 40), 16)
        c.rect(140, 1360, 140 + 800 * left / REVEAL, 1392, (255, 220, 60), 16)
        if left <= 3:
            n = int(left) + 1
            c.text(540, 1490, str(n), 130 * (1 + 0.35 * max(0, (left % 1) - 0.75) * 4))
    elif local > REVEAL + 0.9:
        c.text(540, 1420, answer, 100 * back_out((local - REVEAL - 0.9) / 0.35), colour, 8, INK)
    return c.frame()


def main():
    snd = Soundtrack(TOTAL)
    snd.beat(bpm=96, gain=0.09)
    for i in range(3):
        base = i * ROUND
        snd.add(base, tone(300, 0.25, 12, end=900), 0.5)
        for k in range(3):
            snd.add(base + REVEAL - 3 + k, tone(880, 0.09, 40), 0.55)
        snd.add(base + REVEAL, tone(200, 0.8, 4, end=800), 0.35)
        snd.add(base + REVEAL + 0.9, chime() if i < 2 else chime((784, 622, 523, 392), 0.12), 0.8)
    snd.add(ROUND * 3, chime(), 0.8)
    render("B_illusion_01", TOTAL, draw, snd)


if __name__ == "__main__":
    main()
