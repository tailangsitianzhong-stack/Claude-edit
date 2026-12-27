"""Format C: a million, billion and trillion seconds, zooming out 1000x.

1e6 s = 11.57 days. 1e9 s = 31.69 years. 1e12 s = 31,688 years.
1e15 s = 31.7 million years (365.25-day years). Dinosaurs died out 66 million years ago.
Digits are shown because "billion" means 1e12 in some languages.
"""
import math

from common import Canvas, Soundtrack, back_out, chime, clamp, ease, gradient, mix, render, tone

INK = (12, 16, 30)
BG = gradient((14, 24, 48), (6, 8, 18))
T1, T2, T3, END, TOTAL = 1.6, 4.2, 8.0, 13.0, 15.4
GOLD, CYAN, PINK, SOFT = (255, 214, 64), (70, 214, 240), (255, 98, 160), (190, 205, 240)


def head(c, top, big, colour, age):
    c.text(540, 260, top, 72, stroke=6, stroke_fill=INK)
    if age < 0:
        c.text(540, 380, "= ?", 118, colour, 8, INK)
    else:
        c.text(540, 380, big, 118 * back_out(age / 0.3), colour, 8, INK)


def hook(c, t):
    """One dot becomes a flood of dots."""
    c.text(540, 260, "1,000,000,000", 130, GOLD, 9, INK)
    c.text(540, 390, "SECONDS = ?", 96, stroke=8, stroke_fill=INK)
    zoom = 60 ** ease(t / T1)  # 1x .. 60x more visible per side
    gap = 620 / zoom
    nx, ny = int(520 / gap) + 1, int(420 / gap) + 1
    r = max(2.2, min(60, gap * 0.3))
    for i in range(-nx, nx + 1):
        for j in range(-ny, ny + 1):
            if abs(j * gap) <= 390:  # keep the dots clear of the captions
                c.circle(540 + i * gap, 940 + j * gap, r, GOLD if i == j == 0 else CYAN)
    c.text(540, 1420, "one dot = one second", 52, SOFT, 5, INK)


def suitcase(c, x, y):
    c.rect(x - 45, y - 75, x + 45, y - 30, outline=SOFT, width=12, radius=14)
    c.rect(x - 100, y - 45, x + 100, y + 70, CYAN, 22)
    for dx in (-50, 50):
        c.rect(x + dx - 10, y - 45, x + dx + 10, y + 70, INK)


def days(c, t):
    age = t - T1
    head(c, "1,000,000 seconds", "11.6 DAYS", CYAN, age - 0.9)
    filled = 11.57 * ease(age / 1.0)
    for k in range(12):
        x, y = 140 + (k % 4) * 210, 560 + (k // 4) * 210
        c.rect(x, y, x + 170, y + 170, (255, 255, 255, 30), 26)
        f = clamp(filled - k)
        if f > 0:
            c.rect(x, y, x + 170 * f, y + 170, CYAN, 26 if f > 0.3 else 8)
        c.text(x + 85, y + 85, str(k + 1), 64, INK, 4, (255, 255, 255))
    if age > 1.2:
        suitcase(c, 540, 1330)


def person(c, x, ground, h, colour):
    r = h * 0.16
    c.circle(x, ground - h + r, r, colour)
    c.rect(x - h * 0.17, ground - h + 2.2 * r, x + h * 0.17, ground, colour, h * 0.15)


def year_block(c, x0, y0, w, h, filled, labels, pop=None):
    """4 x 8 block of years inside the box (x0, y0, w, h)."""
    cw, ch = w / 4, h / 8
    for k in range(32):
        x, y = x0 + (k % 4) * cw, y0 + (k // 4) * ch
        p = 1 if pop is None else back_out((pop - k * 0.008) / 0.25)
        if p <= 0:
            continue
        bw = cw * 0.9 * p
        c.rect(x, y, x + bw, y + ch * 0.84, (255, 255, 255, 30), cw * 0.07)
        f = clamp(filled - k)
        if f > 0:
            c.rect(x, y, x + bw * f, y + ch * 0.84, GOLD, cw * 0.05 if f > 0.3 else 2)
        if labels and p > 0.9:
            c.text(x + bw / 2, y + ch * 0.42, str(k + 1), ch * 0.5, INK, 3, (255, 255, 255))


def years(c, t):
    age = t - T2
    head(c, "1,000,000,000 seconds", "31.7 YEARS", GOLD, age - 2.0)
    filled = 31.69 * ease(age / 2.1)
    year_block(c, 110, 520, 880, 768, filled, True, pop=age)
    grow = filled / 31.69
    person(c, 540, 1500, 80 + 120 * grow, GOLD)


def mammoth(c, x, y, s=1.0):
    fur, dark = (176, 116, 80), (130, 82, 58)

    def p(dx, dy):
        return x + dx * s, y + dy * s

    for dx in (-80, -30, 35, 80):
        c.rect(*p(dx - 20, 10), *p(dx + 20, 95), dark, 14 * s)
    c.ellipse(*p(0, -15), 125 * s, 80 * s, fur)
    c.circle(*p(105, -50), 62 * s, fur)
    c.ellipse(*p(78, -52), 28 * s, 40 * s, dark)
    c.line([p(150, -40), p(172, 20), p(170, 70), p(195, 82)], fur, 30 * s)
    c.line([p(135, -5), p(160, 45), p(205, 55), p(230, 20)], (245, 238, 214), 13 * s)
    c.circle(*p(128, -62), 8 * s, INK)


CELL_W, CELL_H, GX, GY = 22, 32, 100, 520


def millennia(c, t):
    """40 x 25 cells, each cell one billion seconds. The camera pulls out of cell 0."""
    age = t - T3
    head(c, "1,000,000,000,000 seconds", "31,700 YEARS", PINK, age - 2.9)
    big = 880 / (CELL_W * 0.9)
    z = big ** (1 - ease(age / 1.8))  # zoom factor, big -> 1
    ox = GX + (110 - GX) * (z - 1) / (big - 1)
    oy = GY + (520 - GY) * (z - 1) / (big - 1)
    lit = max(1, int(1000 * clamp((age - 0.5) / 2.4) ** 1.5))
    cols = min(40, int((1080 - ox) / (CELL_W * z)) + 1)
    rows = min(25, int((1500 - oy) / (CELL_H * z)) + 1)
    for row in range(rows):
        for col in range(cols):
            k = row * 40 + col
            if k == 0:
                continue
            x, y = ox + col * CELL_W * z, oy + row * CELL_H * z
            c.rect(x, y, x + CELL_W * 0.9 * z, y + CELL_H * 0.9 * z,
                   PINK if k < lit else (255, 255, 255, 30), 3)
    w, h = CELL_W * 0.9 * z, CELL_H * 0.9 * z
    if z > 6:  # the years are still visible inside the first cell
        year_block(c, ox, oy, w * 1.02, h * 1.05, 31.69, False)
    else:
        c.rect(ox, oy, ox + w, oy + h, GOLD, 3)
    if 1.8 < age < 2.9:
        c.line([(GX + 10, GY - 8), (GX + 60, GY - 40)], GOLD, 5)
        c.text(GX + 70, GY - 44, "1 billion", 36, GOLD, anchor="lm")
    if age > 3.4:
        a = back_out((age - 3.4) / 0.4)
        mammoth(c, 500, 1410, 0.85 * a)


def outro(c, t):
    age = t - END
    c.text(540, 420, "1,000,000,000,000,000", 100, PINK, 8, INK)
    c.text(540, 540, "SECONDS = ?", 96, stroke=8, stroke_fill=INK)
    mammoth(c, 500, 880 + 8 * math.sin(age * 5), 1.4 * back_out(age / 0.4))
    c.text(540, 1180, "Hint: no more dinosaurs,", 58, SOFT, 5, INK)
    c.text(540, 1260, "but no humans either.", 58, SOFT, 5, INK)
    c.text(540, 1400, "Comment your guess", 66, GOLD, 6, INK)


def draw(t):
    c = Canvas(BG)
    if t < T1:
        hook(c, t)
    elif t < T2:
        days(c, t)
    elif t < T3:
        years(c, t)
    elif t < END:
        millennia(c, t)
    else:
        outro(c, t)
    return c.frame()


def main():
    snd = Soundtrack(TOTAL)
    snd.beat(bpm=104, gain=0.1)
    for start in (0, T1, T2, T3, END):
        snd.add(start, tone(160, 0.45, 7, end=640), 0.6)
    for i in range(12):
        snd.add(T1 + i / 12, tone(500 + 35 * i, 0.08, 40), 0.35)
    for i in range(32):
        snd.add(T2 + 2.0 * i / 32, tone(500 + 22 * i, 0.07, 45), 0.3)
    for i in range(40):
        snd.add(T3 + 0.5 + 2.4 * (i / 40) ** 0.65, tone(600 + 30 * i, 0.05, 60), 0.28)
    for when in (T1 + 0.9, T2 + 2.0, T3 + 2.9):
        snd.add(when, chime(), 0.8)
    render("C_scale_01", TOTAL, draw, snd)


if __name__ == "__main__":
    main()
