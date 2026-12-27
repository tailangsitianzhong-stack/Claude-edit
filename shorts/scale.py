"""Format C: a million, billion and trillion seconds, zooming out 1000x each time.

1e6 s = 11.57 days. 1e9 s = 31.69 years. 1e12 s = 31,688 years (365.25-day years).
"""
from common import Canvas, Soundtrack, back_out, chime, clamp, ease, gradient, mix, render, tone

INK = (12, 16, 30)
BG = gradient((14, 24, 48), (6, 8, 18))
T1, T2, T3, END, TOTAL = 2.0, 6.6, 12.4, 19.0, 22.0
GOLD, CYAN, PINK = (255, 214, 64), (70, 214, 240), (255, 98, 160)


def head(c, top, big, colour, age):
    c.text(540, 260, top, 66, stroke=6, stroke_fill=INK)
    c.text(540, 380, big, 118 * back_out(age / 0.35), colour, 8, INK)


def days(c, t):
    age = t - T1
    head(c, "1 MILLION seconds", "= 11.6 DAYS", CYAN, age - 1.6)
    if age < 1.6:
        c.text(540, 380, "= ...", 118, CYAN, 8, INK)
    filled = 11.57 * ease(age / 1.8)
    for k in range(12):
        x, y = 140 + (k % 4) * 210, 640 + (k // 4) * 210
        c.rect(x, y, x + 170, y + 170, (255, 255, 255, 30), 26)
        f = clamp(filled - k)
        if f > 0:
            c.rect(x, y, x + 170 * f, y + 170, CYAN, 26 if f > 0.3 else 8)
        c.text(x + 85, y + 85, f"DAY {k + 1}", 34, INK if f > 0.6 else (200, 215, 240))
    c.text(540, 1400, "About one vacation.", 60, (190, 205, 240))


def years(c, t):
    age = t - T2
    head(c, "1 BILLION seconds", "= 31.7 YEARS" if age > 2.6 else "= ...", GOLD,
         age - 2.6 if age > 2.6 else 1)
    filled = 31.69 * ease(age / 2.8)
    for k in range(32):
        x, y = 110 + (k % 4) * 218, 540 + (k // 4) * 104
        pop = back_out((age - k * 0.008) / 0.25)
        c.rect(x, y, x + 200 * pop, y + 88, (255, 255, 255, 30), 16)
        f = clamp(filled - k)
        if f > 0:
            c.rect(x, y, x + 200 * f, y + 88, GOLD, 16 if f > 0.2 else 4)
        c.text(x + 100, y + 44, f"YEAR {k + 1}", 30, INK if f > 0.6 else (200, 215, 240))
    if age > 3.2:
        c.text(540, 1445, "A newborn becomes an adult", 52, (190, 205, 240))
        c.text(540, 1515, "with a job.", 52, (190, 205, 240))


def millennia(c, t):
    """40 x 25 grid: each cell is one billion seconds (31.7 years)."""
    age = t - T3
    head(c, "1 TRILLION seconds", "= 31,700 YEARS" if age > 3.6 else "= ...", PINK,
         age - 3.6 if age > 3.6 else 1)
    zoom = ease(age / 1.3)
    cell, ox, oy = 22, 100, 520
    # the previous screen shrinks into the first cell
    if zoom < 1:
        w, h = 860 * (1 - zoom) + 19 * zoom, 816 * (1 - zoom) + 19 * zoom
        x, y = 110 * (1 - zoom) + ox * zoom, 540 * (1 - zoom) + oy * zoom
        c.rect(x, y, x + w, y + h, GOLD, 20 * (1 - zoom) + 3)
    n = int(1000 * clamp((age - 1.3) / 2.5) ** 1.6)
    if zoom >= 1:
        for k in range(1000):
            x, y = ox + (k % 40) * cell, oy + (k // 40) * cell * 1.45
            lit = k < max(n, 1)
            c.rect(x, y, x + 19, y + 29, mix(PINK, (255, 255, 255), 0.0) if lit
                   else (255, 255, 255, 26), 3)
        c.rect(ox, oy, ox + 19, oy + 29, GOLD, 3)
        if age < 3.0:
            c.line([(ox + 10, oy - 8), (ox + 80, oy - 55)], GOLD, 5)
            c.text(ox + 90, oy - 60, "that was 1 billion", 34, GOLD, anchor="lm")
    if age > 4.3:
        c.text(540, 1445, "31,700 years ago:", 56, (190, 205, 240))
        c.text(540, 1520, "mammoths. No farms yet.", 56, stroke=4, stroke_fill=INK)


def draw(t):
    c = Canvas(BG)
    if t < T1:
        c.text(540, 640, "How long is", 90, stroke=6, stroke_fill=INK)
        c.text(540, 800, "1 BILLION", 190 * (1 + 0.05 * ease(t)), GOLD, 10, INK)
        c.text(540, 960, "seconds?", 110, stroke=6, stroke_fill=INK)
        c.text(540, 1180, "Guess now.", 70, PINK)
    elif t < T2:
        days(c, t)
    elif t < T3:
        years(c, t)
    elif t < END:
        millennia(c, t)
    else:
        c.text(540, 660, "Now guess:", 90, stroke=6, stroke_fill=INK)
        c.text(540, 850, "1 QUADRILLION", 130 * back_out((t - END) / 0.4), PINK, 10, INK)
        c.text(540, 1000, "seconds?", 100, stroke=6, stroke_fill=INK)
        c.text(540, 1250, "Comment your guess", 64, GOLD)
    return c.frame()


def main():
    snd = Soundtrack(TOTAL)
    snd.beat(bpm=104, gain=0.1)
    for start in (0, T1, T2, T3, END):
        snd.add(start, tone(160, 0.45, 7, end=640), 0.6)
    for i in range(12):
        snd.add(T1 + 1.8 * i / 12, tone(500 + 35 * i, 0.08, 40), 0.35)
    for i in range(32):
        snd.add(T2 + 2.8 * i / 32, tone(500 + 22 * i, 0.07, 45), 0.3)
    for i in range(40):
        snd.add(T3 + 1.3 + 2.5 * (i / 40) ** 0.65, tone(600 + 30 * i, 0.05, 60), 0.28)
    for when in (T1 + 1.6, T2 + 2.6, T3 + 3.6):
        snd.add(when, chime(), 0.8)
    render("C_scale_01", TOTAL, draw, snd)


if __name__ == "__main__":
    main()
