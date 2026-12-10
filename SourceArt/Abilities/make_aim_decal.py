"""Superhero comic aim-arrow decal (replaces the framework 'Replace this decal' arrow).
Same 4:1 layout as the framework ArrowDecal: tail on the left at the hero, head pointing right."""
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops

OUT = sys.argv[1] if len(sys.argv) > 1 else "decals"
os.makedirs(OUT, exist_ok=True)
W, H = 2048, 512
CY = H / 2
INK = (12, 12, 16, 255)
ORANGE = (242, 98, 46); GOLD = (242, 206, 27); WHITE = (255, 255, 255)


def mask():
    return Image.new("L", (W, H), 0)


def paste(img, col, m):
    img.paste(Image.new("RGBA", (W, H), col if len(col) == 4 else col + (255,)), mask=m)


img = Image.new("RGBA", (W, H), (0, 0, 0, 0))

# halftone trail behind the arrow, growing toward the head
ht = mask(); d = ImageDraw.Draw(ht)
step = 30
for gx in range(60, 1560, step):
    t = (gx - 60) / 1500
    for gy in range(int(CY - 150), int(CY + 151), step):
        off = step // 2 if (gx // step) % 2 else 0
        y = gy + off
        r = step * 0.42 * t * (1 - abs(y - CY) / 170)
        if r > 1:
            d.ellipse([gx - r, y - r, gx + r, y + r], fill=255)
paste(img, ORANGE + (120,), ht)

# arrow body: tapered shaft + big comic head
body = mask(); d = ImageDraw.Draw(body)
shaft = [(70, CY - 22), (1480, CY - 70), (1480, CY + 70), (70, CY + 22)]
head = [(1400, CY - 190), (1990, CY), (1400, CY + 190), (1500, CY)]
d.polygon(shaft, fill=255)
d.polygon(head, fill=255)
paste(img, INK, body.filter(ImageFilter.MaxFilter(27)))
paste(img, ORANGE, body)

# gold core stripe + chevrons running toward the head
core = mask(); d = ImageDraw.Draw(core)
d.polygon([(110, CY - 7), (1460, CY - 26), (1460, CY + 26), (110, CY + 7)], fill=255)
d.polygon([(1470, CY - 95), (1860, CY), (1470, CY + 95), (1540, CY)], fill=255)
paste(img, GOLD, core)
ch = mask(); d = ImageDraw.Draw(ch)
for i, x in enumerate(range(420, 1400, 190)):
    s = 26 + i * 8
    d.polygon([(x - s, CY - s * 1.5), (x + s * 0.9, CY), (x - s, CY + s * 1.5),
               (x - s * 1.6, CY + s * 1.5), (x + s * 0.3 - s, CY), (x - s * 1.6, CY - s * 1.5)], fill=255)
ch = ImageChops.multiply(ch, body)
paste(img, INK, ch.filter(ImageFilter.MaxFilter(7)))
paste(img, WHITE, ch)

# speed lines above/below
sl = mask(); d = ImageDraw.Draw(sl)
for y, x0, x1 in ((CY - 120, 700, 1250), (CY + 120, 760, 1300), (CY - 160, 1000, 1350), (CY + 160, 1050, 1380)):
    d.line([(x0, y), (x1, y)], fill=255, width=12)
paste(img, INK + (200,) if False else (12, 12, 16, 200), sl)

# fade the tail so it emerges from under the hero
a = img.getchannel("A")
fade = Image.linear_gradient("L").rotate(90, expand=True).resize((W, H))  # 0 left -> 255 right
fade = fade.point(lambda v: min(255, int(v * 3.2)))
img.putalpha(ImageChops.multiply(a, fade))

img.resize((1024, 256), Image.LANCZOS).save(os.path.join(OUT, "T_Decal_Q_Aim.png"))
print("ok")
