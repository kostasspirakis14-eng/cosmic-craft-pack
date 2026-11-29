"""The Discord spoiler picture from the Blender renders of spoiler_render.py.
python -I spoiler_compose.py <render prefix> <logo.png> <out.png>

<prefix>_main.png is the picture; every other <prefix>_<layer>.png becomes a dark shape with a glowing edge and a "?".
A file named SPOILER_... is blurred by Discord until it is clicked.
"""
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

PREFIX, LOGO, OUT = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
W, H = 1920, 1080
BOLD = "C:/Windows/Fonts/seguibl.ttf"
PURPLE, CYAN, GOLD, PINK = (168, 85, 247), (34, 211, 238), (255, 213, 74), (255, 120, 190)
OFF = (0, -34)  # the scene a little higher, leaving room for the line at the bottom
TITLE, QUESTION, SOON = "Cosmic Eggs", "Ποιο pet θα σου βγει;", "Σύντομα στον Cosmic Craft"


def space(seed=5):
    img = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):  # deep purple, lighter low down
        t = y / H
        d.line((0, y, W, y), fill=(int(14 + 22 * t), int(8 + 10 * t), int(32 + 50 * t), 255))
    neb = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    nd = ImageDraw.Draw(neb)
    for (x, y, r, c, a) in ((330, 330, 420, PURPLE, 70), (1600, 300, 400, CYAN, 42), (960, 860, 560, PURPLE, 55), (1720, 880, 300, PINK, 32)):
        nd.ellipse((x - r, y - r * 0.7, x + r, y + r * 0.7), fill=c + (a,))
    img.alpha_composite(neb.filter(ImageFilter.GaussianBlur(120)))
    rnd = random.Random(seed)
    d = ImageDraw.Draw(img)
    for _ in range(430):
        x, y = rnd.randrange(W), rnd.randrange(H)
        s = rnd.choice((1, 1, 1, 2, 2, 3))
        c = rnd.choice(((255, 255, 255), (220, 210, 255), (180, 240, 255), GOLD))
        d.rectangle((x, y, x + s - 1, y + s - 1), fill=c + (rnd.randrange(120, 255),))
    return img


def sparkle(d, x, y, r, c):
    d.polygon([(x, y - r), (x + r // 4, y - r // 4), (x + r, y), (x + r // 4, y + r // 4), (x, y + r), (x - r // 4, y + r // 4),
               (x - r, y), (x - r // 4, y - r // 4)], fill=c + (240,))


def glow_text(img, xy, text, size, colour, glow, anchor="mm"):
    font = ImageFont.truetype(BOLD, size)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).text(xy, text, font=font, fill=glow + (255,), anchor=anchor, stroke_width=8, stroke_fill=glow + (255,))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(14)))
    ImageDraw.Draw(img).text(xy, text, font=font, fill=colour + (255,), anchor=anchor, stroke_width=3, stroke_fill=(30, 14, 60, 255))


def tinted(mask, colour, blur, grow=0):
    """The mask as a blurred glow of one colour."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.paste(Image.new("RGBA", (W, H), colour + (255,)), (0, 0), mask.filter(ImageFilter.MaxFilter(grow)) if grow else mask)
    return layer.filter(ImageFilter.GaussianBlur(blur)) if blur else layer


main = Image.open(f"{PREFIX}_main.png").convert("RGBA")
mystery = [Image.open(p).convert("RGBA") for p in sorted(Path(PREFIX).parent.glob(Path(PREFIX).name + "_m*.png")) if not p.name.endswith("_main.png")]

img = space()
# light behind the egg
back = Image.new("RGBA", (W, H), (0, 0, 0, 0))
bd = ImageDraw.Draw(back)
bd.ellipse((560, 250, 1360, 900), fill=CYAN + (70,))
bd.ellipse((690, 330, 1230, 800), fill=(200, 250, 255, 90))
img.alpha_composite(back.filter(ImageFilter.GaussianBlur(90)), OFF)

marks = []
for layer in mystery:  # the pets still secret: a dark shape, a glowing edge, a "?"
    mask = layer.getchannel("A").point(lambda a: 255 if a > 40 else 0)
    img.alpha_composite(tinted(mask, CYAN, 22, grow=9), OFF)
    img.alpha_composite(tinted(mask, PURPLE, 7, grow=7), OFF)
    img.alpha_composite(tinted(mask, (24, 12, 46), 0), OFF)
    bb = mask.getbbox()
    if bb:
        marks.append(((bb[0] + bb[2]) // 2 + OFF[0], (bb[1] + bb[3]) // 2 + OFF[1]))

shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(shadow).ellipse((500, 930, 1420, 1040), fill=(10, 4, 24, 150))
img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(30)), OFF)
img.alpha_composite(tinted(main.getchannel("A"), PURPLE, 26, grow=13).point(lambda v: v), OFF)
img.alpha_composite(main, OFF)

d = ImageDraw.Draw(img)
rnd = random.Random(11)
for _ in range(16):  # sparkles round the egg
    x, y = 960 + rnd.randrange(-330, 331), 520 + rnd.randrange(-250, 200)
    if abs(x - 960) < 150 and 330 < y < 760:
        continue
    sparkle(d, x, y + OFF[1], rnd.randrange(7, 15), rnd.choice((GOLD, CYAN, (255, 255, 255))))
for x, y in marks:
    glow_text(img, (x, y), "?", 150, GOLD, (180, 120, 20))

glow_text(img, (W // 2, 102), TITLE, 124, GOLD, PURPLE)
glow_text(img, (W // 2, 208), QUESTION, 58, (255, 255, 255), PURPLE)
glow_text(img, (W // 2, 1022), SOON, 54, CYAN, (20, 90, 120))
logo = Image.open(LOGO).convert("RGBA").resize((150, 150), Image.NEAREST)
img.alpha_composite(logo, (W - 190, H - 190))
img.convert("RGB").save(OUT)
print(OUT)
