"""Channel icons (800x800, shown cropped to a circle), drawn with the video characters."""
from PIL import Image

from common import Canvas, OUT, SS, gradient
from survivor import CAST, INK, creature, hexagon

NAMES = [c[0] for c in CAST]
SIZE = 800  # drawn in a corner of the video canvas, then cropped


def base(top, bottom):
    img = Image.new("RGB", (1080 * SS, 1920 * SS))
    img.paste(gradient(top, bottom).resize((SIZE * SS, SIZE * SS)), (0, 0))
    return Canvas(img)


def tile(c, x, y, r, colour=(255, 184, 92)):
    """A floor tile seen at an angle, so it reads as ground and not as a body."""
    def face(dy):
        return [(px, y + (py - y) * 0.4 + dy) for px, py in hexagon(x, y, r)]

    c.poly(face(r * 0.22), (120, 72, 60), INK, 10)
    c.poly(face(0), colour, INK, 10)
    c.line([(x - r * .7, y - r * .05), (x - r * .4, y + r * .08), (x - r * .48, y + r * .24)],
           (150, 66, 30), 10)


def solo(name):
    c = base((60, 30, 110), (220, 60, 40))
    tile(c, 400, 645, 270)
    creature(c, 400, 420, 215, NAMES.index(name), look=(0, 0.2))
    return c


def duo():
    c = base((30, 18, 60), (170, 36, 30))
    tile(c, 275, 600, 150)
    tile(c, 540, 618, 150)
    creature(c, 275, 440, 150, NAMES.index("RUE"), look=(1, 0))
    creature(c, 540, 455, 150, NAMES.index("TOTO"), look=(-1, 0))
    return c


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for label, c in (("1_kiki", solo("KIKI")), ("2_nib", solo("NIB")), ("3_duo", duo())):
        path = OUT / f"icon_{label}.png"
        c.img.crop((0, 0, SIZE * SS, SIZE * SS)).reduce(SS).save(path)
        print(path)
