"""Item icon / rarity decal generator for the superhero RPG UI (UIFramework).

Draws every item icon in the same flat comic style as AssetSheet_v1:
bold silhouette, dark navy outline, one light 'shine' shard per shape.
Run:  python make_item_art.py <out_dir>
"""
import math, sys, os
from PIL import Image, ImageDraw, ImageFilter, ImageChops

OUT = sys.argv[1] if len(sys.argv) > 1 else "out_comic"
os.makedirs(OUT, exist_ok=True)

SS = 4            # supersample factor
U = 256           # logical icon size
N = U * SS        # canvas size
OUTLINE = (16, 22, 42, 255)

# palette (from the project style guide)
HEALTH = (242, 98, 46); HEALTH_D = (196, 60, 26); HEALTH_L = (255, 160, 120)
STAM = (0, 194, 255); STAM_D = (0, 130, 196); STAM_L = (150, 236, 255)
MANA = (157, 78, 221); MANA_D = (108, 46, 170); MANA_L = (205, 160, 255)
GOLD = (242, 206, 27); GOLD_D = (200, 150, 10); GOLD_L = (255, 240, 150)
BLUE = (7, 98, 217); BLUE_D = (4, 62, 150); BLUE_L = (90, 169, 255)
NAVY = (22, 37, 68); NAVY_L = (44, 66, 110)
STEEL = (150, 160, 178); STEEL_D = (96, 106, 126); STEEL_L = (214, 222, 234)
WHITE = (245, 248, 255); GREEN = (72, 214, 120); GREEN_D = (36, 150, 76); GREEN_L = (170, 245, 190)
BROWN = (140, 92, 60); BROWN_D = (96, 60, 38); RED = (220, 40, 50)
CARBON = (58, 64, 78); CARBON_L = (100, 108, 126)


def s(v):
    return v * SS


def pts(p):
    return [(x * SS, y * SS) for x, y in p]


INK = (12, 12, 16, 255)


def _darken(c, k):
    return tuple(int(v * k) for v in c[:3]) + ((c[3],) if len(c) > 3 else (255,))


_DOTS = {}


def halftone(intensity, step=SS * 8):
    """Ben-Day dot mask: dot radius follows the intensity map (comic print look)."""
    w, h = intensity.size
    out = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(out)
    px = intensity.load()
    for gy in range(0, h, step):
        off = step // 2 if (gy // step) % 2 else 0
        for gx in range(off, w, step):
            v = px[min(gx, w - 1), min(gy, h - 1)]
            if v < 12:
                continue
            r = (v / 255) ** 0.7 * step * 0.78
            d.ellipse([gx - r, gy - r, gx + r, gy + r], fill=255)
    return out


class Icon:
    """Comic-book icon: every shape gets an ink line, a cel-shadow on the
    lower-right side and Ben-Day halftone dots inside that shadow."""

    def __init__(self):
        self.col = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        self.mask = Image.new("L", (N, N), 0)
        self.d = ImageDraw.Draw(self.col)
        self.m = ImageDraw.Draw(self.mask)

    def _shape(self, draw, fill, sil=True, ink=True, shade=True):
        m = Image.new("L", (N, N), 0)
        draw(ImageDraw.Draw(m))
        if sil:
            self.mask.paste(255, mask=m)
        fill = tuple(fill) if len(fill) == 4 else tuple(fill) + (255,)
        layer = Image.new("RGBA", (N, N), fill)
        self.col.paste(layer, mask=m)
        if fill[3] < 255:
            return
        bb = m.getbbox()
        big = max(bb[2] - bb[0], bb[3] - bb[1]) if bb else 0
        if big < SS * 50:
            shade = False
        if big < SS * 34:
            ink = False
        if shade:
            k = SS * 13
            shifted = ImageChops.offset(m, -k, -k)
            cres = ImageChops.subtract(m, shifted)
            inten = cres.filter(ImageFilter.GaussianBlur(SS * 7))
            inten = ImageChops.multiply(inten, m)
            solid = inten.point(lambda v: 255 if v > 120 else 0)
            dots = halftone(inten.point(lambda v: min(255, v * 2)))
            sh = Image.new("RGBA", (N, N), _darken(fill, 0.7))
            self.col.paste(sh, mask=ImageChops.multiply(ImageChops.lighter(solid, dots), m))
        if ink:
            er = m.filter(ImageFilter.GaussianBlur(SS * 1.6)).point(lambda v: 255 if v > 235 else 0)
            edge = ImageChops.subtract(m, er)
            self.col.paste(Image.new("RGBA", (N, N), INK), mask=edge)

    def poly(self, p, fill, sil=True, shade=True):
        self._shape(lambda d: d.polygon(pts(p), fill=255), fill, sil, shade=shade)

    def ell(self, box, fill, sil=True, shade=True):
        b = [s(v) for v in box]
        self._shape(lambda d: d.ellipse(b, fill=255), fill, sil, shade=shade)

    def rect(self, box, fill, r=0, sil=True, shade=True):
        b = [s(v) for v in box]
        self._shape(lambda d: d.rounded_rectangle(b, radius=s(r), fill=255), fill, sil, shade=shade)

    def line(self, p, fill, w, sil=True):
        def dr(d):
            d.line(pts(p), fill=255, width=s(w), joint="curve")
            for x, y in (p[0], p[-1]):
                r = w / 2
                d.ellipse([s(x - r), s(y - r), s(x + r), s(y + r)], fill=255)
        dark = sum(fill[:3]) < 120
        self._shape(dr, fill, sil, ink=not dark and w >= 10, shade=False)

    def arc(self, box, a0, a1, fill, w, sil=True):
        b = [s(v) for v in box]
        self._shape(lambda d: d.arc(b, a0, a1, fill=255, width=s(w)), fill, sil, ink=w >= 10, shade=False)

    def detail_line(self, p, w=4, fill=OUTLINE):
        self.line(p, INK if fill == OUTLINE else fill, w, sil=False)

    def shine(self, p, alpha=150):
        m = Image.new("L", (N, N), 0)
        ImageDraw.Draw(m).polygon(pts(p), fill=255)
        self.col.paste(Image.new("RGBA", (N, N), (255, 255, 255, 255)), mask=m.point(lambda v: v * min(255, alpha + 60) // 255))

    def finish(self, glow=None):
        out = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        if glow:
            g = self.mask.filter(ImageFilter.GaussianBlur(s(10)))
            layer = Image.new("RGBA", (N, N), glow + (0,))
            layer.putalpha(g.point(lambda v: int(v * 0.8)))
            out.alpha_composite(layer)
        ol = self.mask.filter(ImageFilter.GaussianBlur(s(3.2))).point(lambda v: 255 if v > 14 else 0)
        ol = ol.filter(ImageFilter.GaussianBlur(SS * 0.6))
        o = Image.new("RGBA", (N, N), INK)
        o.putalpha(ol)
        out.alpha_composite(o)
        c = self.col.copy()
        c.putalpha(ImageChops.multiply(c.getchannel("A"), self.mask))
        out.alpha_composite(c)
        return out.resize((U, U), Image.LANCZOS)


def star(cx, cy, r, ri=None, n=5, rot=-90):
    ri = ri or r * 0.45
    p = []
    for i in range(n * 2):
        rr = r if i % 2 == 0 else ri
        a = math.radians(rot + i * 180 / n)
        p.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return p


def ngon(cx, cy, r, n, rot=0):
    return [(cx + r * math.cos(math.radians(rot + i * 360 / n)), cy + r * math.sin(math.radians(rot + i * 360 / n))) for i in range(n)]


def bolt(cx, cy, k=1.0):
    p = [(8, -40), (-16, 4), (0, 4), (-8, 40), (18, -8), (2, -8), (12, -40)]
    return [(cx + x * k, cy + y * k) for x, y in p]


def cross(cx, cy, a, b):
    return [(cx - a, cy - b), (cx + a, cy - b), (cx + a, cy - a), (cx + b, cy - a), (cx + b, cy + a), (cx + a, cy + a),
            (cx + a, cy + b), (cx - a, cy + b), (cx - a, cy + a), (cx - b, cy + a), (cx - b, cy - a), (cx - a, cy - a)]


def rot(p, ang, cx=128, cy=128):
    a = math.radians(ang); c, sn = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * c - (y - cy) * sn, cy + (x - cx) * sn + (y - cy) * c) for x, y in p]


ICONS = {}


def icon(name, glow=None):
    def deco(fn):
        ICONS[name] = (fn, glow)
        return fn
    return deco

# ------------------------------------------------------------------ MEDIC (consumables)

@icon("ProteinBar")
def _(i):
    body = rot([(40, 100), (216, 100), (216, 156), (40, 156)], -20)
    i.poly(body, GOLD)
    i.poly(rot([(40, 100), (78, 100), (78, 156), (40, 156)], -20), BROWN)          # torn end shows the bar
    i.poly(rot([(78, 96), (88, 104), (78, 112), (88, 120), (78, 128), (88, 136), (78, 144), (88, 152), (78, 160)], -20), GOLD_D, sil=False)
    i.poly(rot([(100, 112), (200, 112), (200, 144), (100, 144)], -20), HEALTH, sil=False)  # label band
    i.poly(rot(star(150, 128, 13), -20), WHITE, sil=False)
    i.poly(rot([(204, 96), (222, 92), (222, 164), (204, 160)], -20), GOLD_D)       # crimp
    i.shine(rot([(90, 104), (210, 104), (210, 110), (90, 110)], -20), 170)


@icon("NanoHealStim")
def _(i):
    i.rect((58, 104, 206, 152), STEEL_L, r=24)
    i.rect((86, 112, 150, 144), HEALTH, r=6, sil=False)
    i.poly(cross(118, 128, 5, 13), WHITE, sil=False)
    i.rect((186, 96, 226, 160), BLUE, r=12)                                         # plunger cap
    i.rect((30, 120, 62, 136), STEEL_D, r=4)                                         # needle guard
    i.line([(12, 128), (32, 128)], STEEL, 5)
    i.shine([(66, 108), (180, 108), (180, 114), (66, 114)], 190)


@icon("AdrenalineShot")
def _(i):
    p = lambda q: rot(q, -40)
    i.poly(p([(70, 108), (180, 108), (180, 148), (70, 148)]), STEEL_L)
    i.poly(p([(76, 114), (150, 114), (150, 142), (76, 142)]), STAM, sil=False)
    i.poly(p([(180, 98), (194, 98), (194, 158), (180, 158)]), STEEL_D)
    i.poly(p([(194, 120), (226, 120), (226, 136), (194, 136)]), STEEL)
    i.poly(p([(222, 104), (234, 104), (234, 152), (222, 152)]), BLUE)
    i.poly(p([(50, 122), (70, 118), (70, 138), (50, 134)]), STEEL)
    i.line(p([(20, 128), (50, 128)]), STEEL_L, 4)
    i.poly(p([b for b in bolt(112, 128, 0.32)]), WHITE, sil=False)
    for x in (96, 120, 144):
        i.detail_line(p([(x, 108), (x, 118)]), 3)
    i.shine(p([(78, 110), (176, 110), (176, 114), (78, 114)]), 180)


@icon("PowerCell")
def _(i):
    i.rect((80, 52, 176, 216), NAVY, r=14)
    i.rect((104, 34, 152, 56), STEEL, r=5)
    for k, y in enumerate((70, 116, 162)):
        i.rect((94, y, 162, y + 38), MANA if k else MANA_L, r=6, sil=False)
    i.poly(bolt(128, 134, 1.1), GOLD, sil=False)
    i.shine([(88, 60), (98, 60), (98, 206), (88, 206)], 120)


@icon("MedKit")
def _(i):
    i.rect((92, 54, 164, 82), STEEL_D, r=10)
    i.rect((104, 62, 152, 78), (0, 0, 0, 0), r=4, sil=False)
    i.rect((34, 72, 222, 210), WHITE, r=18)
    i.rect((34, 72, 222, 104), HEALTH, r=18, sil=False)
    i.rect((34, 92, 222, 104), HEALTH, sil=False)
    i.poly(cross(128, 156, 13, 36), HEALTH, sil=False)
    i.detail_line([(34, 104), (222, 104)], 4)
    i.shine([(46, 80), (210, 80), (210, 86), (46, 86)], 160)


@icon("HyperStim", glow=STAM)
def _(i):
    i.poly(ngon(128, 132, 82, 6, 30), NAVY)
    i.poly(ngon(128, 132, 64, 6, 30), NAVY_L, sil=False)
    i.rect((104, 70, 152, 196), STEEL_L, r=20)
    i.rect((110, 104, 146, 190), STAM, r=16, sil=False)
    i.rect((100, 54, 156, 80), BLUE, r=6)
    i.poly(bolt(128, 148, 0.7), WHITE, sil=False)
    i.shine([(112, 76), (120, 76), (120, 184), (112, 184)], 170)


@icon("OverchargeCell", glow=MANA)
def _(i):
    gem = [(128, 26), (184, 82), (184, 174), (128, 230), (72, 174), (72, 82)]
    i.poly(gem, MANA)
    i.poly([(128, 26), (184, 82), (128, 104), (72, 82)], MANA_L, sil=False)
    i.poly([(128, 230), (184, 174), (128, 150), (72, 174)], MANA_D, sil=False)
    i.poly(bolt(128, 128, 0.9), GOLD, sil=False)
    i.rect((52, 112, 76, 144), STEEL, r=4); i.rect((180, 112, 204, 144), STEEL, r=4)
    i.poly(star(206, 52, 18, 6, 4), WHITE); i.poly(star(52, 206, 13, 5, 4), WHITE)


@icon("PhoenixSerum", glow=HEALTH)
def _(i):
    # flame wings
    wingL = [(108, 150), (40, 70), (62, 120), (24, 108), (64, 160), (44, 168), (100, 184)]
    i.poly(wingL, GOLD); i.poly([(256 - x, y) for x, y in wingL], GOLD)
    i.poly([(104, 154), (58, 98), (78, 140), (54, 140), (100, 176)], HEALTH, sil=False)
    i.poly([(152, 154), (198, 98), (178, 140), (202, 140), (156, 176)], HEALTH, sil=False)
    # flask
    i.ell((86, 120, 170, 210), STEEL_L)
    i.rect((112, 70, 144, 130), STEEL_L, r=4)
    i.rect((106, 54, 150, 76), BROWN, r=5)
    i.ell((94, 140, 162, 204), HEALTH, sil=False)
    i.poly([(128, 148), (142, 172), (134, 170), (138, 194), (118, 166), (126, 168)], GOLD, sil=False)
    i.shine([(100, 150), (110, 140), (112, 180), (102, 176)], 180)

# ------------------------------------------------------------------ CRAFTSMAN (materials)

@icon("BioSample")
def _(i):
    i.ell((30, 116, 226, 214), STEEL_L)
    i.ell((44, 124, 212, 200), GREEN_L, sil=False)
    for bx, by, r in ((90, 160, 22), (140, 150, 16), (170, 172, 14), (118, 182, 10)):
        i.ell((bx - r, by - r, bx + r, by + r), GREEN, sil=False)
    # DNA double helix floating above the dish
    a=[(128 + 24 * math.sin(t / 10), 18 + t) for t in range(0, 92, 4)]
    b=[(128 - 24 * math.sin(t / 10), 18 + t) for t in range(0, 92, 4)]
    for t in range(6, 90, 14):
        i.line([(128 + 24 * math.sin(t / 10), 18 + t), (128 - 24 * math.sin(t / 10), 18 + t)], GREEN_L, 4, sil=False)
    i.line(a, GREEN, 8); i.line(b, GREEN_D, 8)
    i.shine([(56, 128), (110, 122), (110, 128), (60, 136)], 170)


@icon("NanoFibre")
def _(i):
    i.rect((70, 40, 186, 62), BROWN, r=6)
    i.rect((70, 194, 186, 216), BROWN, r=6)
    i.rect((86, 62, 170, 194), STAM)
    for y in range(70, 192, 12):
        i.detail_line([(86, y), (170, y + 6)], 3, STAM_D)
    i.line([(170, 150), (214, 176), (230, 220)], STAM, 7)
    i.shine([(94, 66), (102, 66), (102, 190), (94, 190)], 150)


@icon("CarbonStrut")
def _(i):
    a = [(40, 196), (196, 40), (216, 60), (60, 216)]
    b = [(40, 60), (60, 40), (216, 196), (196, 216)]
    i.poly(b, CARBON); i.poly(a, CARBON_L)
    for t in (0.25, 0.5, 0.75):
        x = 40 + t * 156; y = 196 - t * 156
        i.ell((x + 4, y + 4, x + 16, y + 16), STEEL_L, sil=False)
    i.shine([(48, 194), (194, 48), (200, 54), (54, 200)], 110)


@icon("SynthWeave")
def _(i):
    i.poly([(36, 92), (196, 60), (220, 176), (60, 208)], BLUE)
    i.poly([(196, 60), (220, 176), (200, 190), (182, 76)], BLUE_D, sil=False)
    for k in range(-6, 8):
        x0 = 30 + k * 22
        i.detail_line([(x0, 70), (x0 + 60, 220)], 3, BLUE_L)
        i.detail_line([(x0 + 60, 50), (x0, 210)], 3, BLUE_D)
    i.poly([(36, 92), (196, 60), (198, 70), (40, 102)], (255, 255, 255, 120), sil=False)


@icon("MeteorFragment")
def _(i):
    rock = [(60, 80), (118, 40), (190, 64), (222, 136), (190, 206), (110, 222), (44, 170), (36, 116)]
    i.poly(rock, BROWN_D)
    i.poly([(60, 80), (118, 40), (190, 64), (160, 100), (90, 104)], BROWN, sil=False)
    for p in ([(84, 120), (120, 140), (110, 178), (140, 200)], [(120, 140), (170, 128), (196, 150)], [(150, 76), (160, 110)]):
        i.line(p, STAM_L, 7, sil=False)
        i.line(p, STAM, 3, sil=False)
    i.ell((150, 160, 170, 180), MANA_L, sil=False)


@icon("TitanAlloy")
def _(i):
    def ingot(ox, oy):
        i.poly([(ox, oy + 30), (ox + 30, oy), (ox + 120, oy), (ox + 150, oy + 30), (ox + 150, oy + 54), (ox, oy + 54)], STEEL)
        i.poly([(ox, oy + 30), (ox + 30, oy), (ox + 120, oy), (ox + 150, oy + 30)], STEEL_L, sil=False)
        i.detail_line([(ox, oy + 30), (ox + 150, oy + 30)], 3)
    ingot(26, 150); ingot(80, 150); ingot(52, 96)
    i.poly(star(128, 112, 10), BLUE, sil=False)


@icon("CreditChip")
def _(i):
    i.rect((30, 64, 226, 192), BLUE, r=16)
    i.rect((30, 150, 226, 172), NAVY, sil=False)
    i.rect((52, 84, 104, 128), GOLD, r=8, sil=False)
    for x in (68, 88): i.detail_line([(x, 84), (x, 128)], 3, GOLD_D)
    i.detail_line([(52, 106), (104, 106)], 3, GOLD_D)
    i.ell((158, 84, 206, 132), GOLD, sil=False)
    i.poly(star(182, 108, 14), GOLD_D, sil=False)
    i.shine([(40, 70), (216, 70), (216, 76), (40, 76)], 150)


@icon("QuantumCore", glow=MANA)
def _(i):
    i.arc((20, 86, 236, 170), 0, 360, MANA_L, 9)
    i.ell((74, 74, 182, 182), MANA)
    i.ell((92, 92, 164, 164), MANA_L, sil=False)
    i.ell((108, 108, 148, 148), WHITE, sil=False)
    i.line([(54, 202), (202, 54)], STAM, 7)
    i.ell((196, 48, 216, 68), STAM_L); i.ell((40, 190, 58, 208), STAM_L)
    i.shine([(96, 90), (126, 80), (110, 104)], 200)


@icon("StarHeartShard", glow=GOLD)
def _(i):
    sh = [(128, 18), (164, 96), (238, 112), (178, 160), (196, 238), (128, 196), (60, 238), (78, 160), (18, 112), (92, 96)]
    i.poly(sh, GOLD)
    i.poly([(128, 18), (164, 96), (128, 130), (92, 96)], GOLD_L, sil=False)
    i.poly([(128, 130), (178, 160), (196, 238), (128, 196)], GOLD_D, sil=False)
    i.poly([(128, 130), (78, 160), (18, 112), (92, 96)], GOLD_L, sil=False)
    i.poly(ngon(128, 138, 22, 4, 45), WHITE, sil=False)

# ------------------------------------------------------------------ SUIT ENGINEER (equipment)

@icon("ArcBracers")
def _(i):
    i.poly([(62, 60), (194, 60), (210, 196), (46, 196)], BLUE)
    i.ell((62, 44, 194, 76), BLUE_L)
    i.ell((76, 50, 180, 70), NAVY, sil=False)
    i.ell((46, 180, 210, 212), BLUE_D)
    i.line([(80, 128), (104, 104), (124, 140), (148, 108), (176, 132)], STAM_L, 9, sil=False)
    i.line([(80, 128), (104, 104), (124, 140), (148, 108), (176, 132)], STAM, 3, sil=False)
    for x, y in ((76, 92), (180, 92), (66, 168), (190, 168)): i.ell((x - 6, y - 6, x + 6, y + 6), STEEL_L, sil=False)
    i.shine([(72, 80), (82, 80), (68, 186), (58, 186)], 130)

@icon("EmblemPendant", glow=MANA)
def _(i):
    i.arc((60, 6, 196, 150), 200, 340, STEEL, 6)
    i.poly(ngon(128, 152, 74, 8, 22.5), GOLD)
    i.poly(ngon(128, 152, 56, 8, 22.5), MANA, sil=False)
    i.poly(star(128, 152, 40), GOLD_L, sil=False)
    i.rect((116, 62, 140, 84), GOLD, r=4)
    i.shine([(80, 120), (110, 100), (100, 124)], 170)


@icon("GravBoots")
def _(i):
    boot = [(78, 30), (150, 30), (150, 140), (220, 162), (226, 196), (64, 196), (64, 140)]
    i.poly(boot, BLUE)
    i.poly([(64, 176), (226, 176), (226, 196), (64, 196)], NAVY, sil=False)
    i.poly([(78, 30), (150, 30), (150, 52), (78, 52)], BLUE_L, sil=False)
    i.poly(bolt(112, 104, 0.6), GOLD, sil=False)
    for x in (92, 142, 192):
        i.poly([(x - 14, 196), (x + 14, 196), (x + 6, 236), (x - 6, 236)], STAM)
        i.poly([(x - 6, 200), (x + 6, 200), (x, 228)], STAM_L, sil=False)


@icon("GripGauntlets")
def _(i):
    i.rect((76, 150, 180, 226), BLUE_D, r=10)
    i.rect((60, 70, 196, 166), BLUE, r=30)
    for k in range(4):
        x = 66 + k * 32
        i.rect((x, 46, x + 30, 104), BLUE, r=14)
        i.detail_line([(x + 4, 92), (x + 26, 92)], 3)
    i.rect((30, 100, 80, 140), BLUE, r=18)
    i.poly(star(128, 128, 18), GOLD, sil=False)
    i.rect((76, 186, 180, 196), STAM, sil=False)


@icon("KevlarChestRig")
def _(i):
    vest = [(70, 32), (104, 32), (128, 64), (152, 32), (186, 32), (222, 80), (206, 226), (50, 226), (34, 80)]
    i.poly(vest, NAVY_L)
    i.poly([(64, 110), (192, 110), (192, 154), (64, 154)], CARBON, sil=False)
    for x in (72, 116, 160):
        i.rect((x, 160, x + 32, 200), CARBON_L, r=4, sil=False)
    i.poly(star(128, 132, 16), STEEL_L, sil=False)
    i.detail_line([(128, 64), (128, 104)], 4)


@icon("LegPlating")
def _(i):
    i.poly([(96, 20), (170, 20), (180, 110), (164, 236), (100, 236), (84, 110)], STEEL)
    i.poly([(96, 20), (170, 20), (166, 46), (100, 46)], STEEL_L, sil=False)
    i.ell((98, 96, 166, 150), BLUE)                                                   # knee guard
    i.ell((112, 108, 152, 138), BLUE_L, sil=False)
    i.detail_line([(108, 170), (156, 170)], 4); i.detail_line([(110, 202), (154, 202)], 4)
    i.shine([(104, 52), (112, 52), (106, 92), (98, 92)], 150)


@icon("PowerRing", glow=GOLD)
def _(i):
    i.arc((48, 72, 208, 232), 0, 360, GOLD, 26)
    i.arc((56, 80, 200, 224), 200, 340, GOLD_L, 8, sil=False)
    i.poly(ngon(128, 76, 46, 6, 0), GOLD_D)
    i.poly(ngon(128, 76, 34, 6, 0), STAM, sil=False)
    i.poly([(128, 42), (158, 59), (128, 76), (98, 59)], STAM_L, sil=False)
    i.poly(star(194, 34, 14, 5, 4), WHITE); i.poly(star(60, 40, 10, 4, 4), WHITE)


@icon("StealthCape", glow=MANA)
def _(i):
    i.poly([(84, 30), (172, 30), (226, 222), (178, 206), (128, 230), (78, 206), (30, 222)], MANA_D)
    i.poly([(84, 30), (172, 30), (196, 120), (128, 96), (60, 120)], MANA, sil=False)
    for x0, x1 in ((110, 84), (146, 172)): i.detail_line([(x0, 60), (x1, 200)], 3, (60, 24, 100, 255))
    i.rect((72, 22, 184, 46), GOLD, r=8)
    i.ell((116, 20, 140, 48), GOLD_L, sil=False)


@icon("TacticalVisor")
def _(i):
    i.poly([(20, 104), (236, 104), (220, 168), (150, 176), (128, 158), (106, 176), (36, 168)], NAVY)
    i.poly([(40, 116), (118, 116), (112, 158), (48, 156)], STAM, sil=False)
    i.poly([(138, 116), (216, 116), (208, 156), (144, 158)], STAM, sil=False)
    i.poly([(48, 120), (100, 120), (60, 150)], STAM_L, sil=False)
    i.poly([(146, 120), (198, 120), (158, 150)], STAM_L, sil=False)
    i.rect((6, 120, 26, 150), STEEL, r=4); i.rect((230, 120, 250, 150), STEEL, r=4)
    i.line([(150, 132), (200, 132)], HEALTH, 3, sil=False)


@icon("TitanPauldrons")
def _(i):
    i.poly([(36, 168), (40, 104), (90, 54), (170, 46), (220, 80), (226, 150), (150, 128), (96, 140)], STEEL)
    i.poly([(40, 104), (90, 54), (170, 46), (220, 80), (180, 84), (110, 92)], STEEL_L, sil=False)
    i.poly([(44, 196), (52, 160), (100, 152), (156, 140), (222, 160), (214, 198), (140, 178)], BLUE)
    for x, y in ((80, 116), (130, 100), (184, 104)): i.ell((x - 7, y - 7, x + 7, y + 7), STEEL_D, sil=False)


@icon("UtilityBelt")
def _(i):
    i.rect((14, 104, 242, 152), BROWN_D, r=8)
    for x in (26, 70, 166, 210):
        i.rect((x - 4, 92, x + 30, 176), GOLD_D if x in (70, 166) else BROWN, r=6)
        i.detail_line([(x - 4, 116), (x + 30, 116)], 3)
    i.rect((104, 88, 152, 168), GOLD, r=10)
    i.rect((114, 100, 142, 156), NAVY, r=6, sil=False)
    i.poly(star(128, 128, 11), GOLD_L, sil=False)

# ------------------------------------------------------------------ GADGETEER (weapons)

@icon("IronShield")
def _(i):
    sh = [(40, 34), (216, 34), (216, 120), (196, 176), (128, 232), (60, 176), (40, 120)]
    i.poly(sh, STEEL_D)
    i.poly([(52, 46), (204, 46), (204, 118), (186, 168), (128, 216), (70, 168), (52, 118)], STEEL, sil=False)
    i.poly([(52, 96), (128, 150), (204, 96), (204, 124), (128, 178), (52, 124)], HEALTH, sil=False)
    i.poly(bolt(128, 92, 0.75), GOLD, sil=False)
    for x, y in ((56, 52), (200, 52), (56, 112), (200, 112), (128, 206)):
        i.ell((x - 5, y - 5, x + 5, y + 5), STEEL_L, sil=False)
    i.shine([(58, 50), (110, 50), (64, 110)], 120)

@icon("BowArrow")
def _(i):
    limb = [(72, 22), (108, 40), (138, 80), (148, 128), (138, 176), (108, 216), (72, 234)]
    i.line(limb, CARBON, 14)
    i.line(limb[:3], CARBON_L, 5, sil=False)
    i.rect((136, 106, 160, 150), HEALTH, r=6)
    i.line([(74, 24), (74, 232)], STEEL_L, 3)
    i.line([(60, 128), (226, 128)], BROWN, 7)
    i.poly([(222, 112), (252, 128), (222, 144)], STEEL_L)
    i.poly([(64, 128), (42, 106), (28, 106), (50, 128), (28, 150), (42, 150)], GREEN)

@icon("PulseBlaster")
def _(i):
    i.poly([(40, 84), (196, 84), (214, 102), (214, 130), (40, 130)], NAVY_L)
    i.poly([(60, 128), (110, 128), (96, 214), (48, 214)], CARBON)
    i.rect((196, 96, 244, 120), STEEL, r=4)
    i.ell((150, 92, 184, 122), STAM, sil=False)
    i.ell((158, 98, 176, 116), STAM_L, sil=False)
    for x in (66, 86, 106, 126): i.rect((x, 92, x + 10, 122), BLUE, r=2, sil=False)
    i.arc((96, 120, 140, 168), 0, 180, STEEL, 6)
    i.shine([(48, 88), (190, 88), (190, 94), (48, 94)], 150)


@icon("Hammer", glow=STAM)
def _(i):
    i.line([(80, 214), (150, 104)], BROWN, 16)
    i.rect((70, 196, 98, 230), CARBON, r=4)
    i.poly(rot([(84, 54), (204, 54), (204, 120), (84, 120)], 33), STEEL)
    i.poly(rot([(84, 54), (204, 54), (204, 70), (84, 70)], 33), STEEL_L, sil=False)
    i.poly(rot(bolt(144, 88, 0.55), 33), GOLD, sil=False)
    i.line([(214, 40), (232, 66), (214, 78), (240, 106)], STAM, 5)
    i.line([(40, 92), (22, 112), (40, 120)], STAM, 5)


@icon("PlasmaBlade", glow=HEALTH)
def _(i):
    p = lambda q: rot(q, -45)
    i.poly(p([(116, 18), (140, 18), (148, 160), (108, 160)]), HEALTH)
    i.poly(p([(122, 30), (134, 30), (138, 152), (118, 152)]), GOLD_L, sil=False)
    i.poly(p([(116, 18), (128, 4), (140, 18)]), HEALTH)
    i.poly(p([(74, 160), (182, 160), (170, 180), (86, 180)]), GOLD)
    i.poly(p([(116, 180), (140, 180), (138, 230), (118, 230)]), NAVY_L)
    i.poly(p([(110, 228), (146, 228), (140, 248), (116, 248)]), GOLD_D)


def make_icons():
    for name, (fn, glow) in ICONS.items():
        ic = Icon(); fn(ic)
        ic.finish(glow).save(os.path.join(OUT, f"T_Item_{name}.png"))

# ------------------------------------------------------------------ rarity decals (icon backdrops)

RARITY = {
    "Common": (138, 148, 166),
    "Uncommon": (72, 214, 120),
    "Rare": (79, 163, 255),
    "Epic": (176, 102, 240),
    "Legendary": (242, 206, 27),
}
RAYS = {"Common": 0, "Uncommon": 0, "Rare": 8, "Epic": 12, "Legendary": 16}


def make_decals():
    for i_, (name, c) in enumerate(RARITY.items()):
        D = N
        img = Image.new("RGBA", (D, D), (0, 0, 0, 0))
        # 1. radial glow
        glow = Image.new("L", (D, D), 0)
        gd = ImageDraw.Draw(glow)
        for k in range(60, 0, -1):
            r = D * 0.5 * k / 60
            gd.ellipse([D / 2 - r, D / 2 - r, D / 2 + r, D / 2 + r], fill=int(255 * (1 - k / 60) ** 1.6 * (0.55 + 0.1 * i_)))
        lay = Image.new("RGBA", (D, D), c + (0,)); lay.putalpha(glow); img.alpha_composite(lay)
        # 2. sunburst rays for higher tiers (comic 'reveal' feel)
        n = RAYS[name]
        if n:
            rays = Image.new("L", (D, D), 0); rd = ImageDraw.Draw(rays)
            for k in range(n):
                a0 = math.radians(k * 360 / n); a1 = a0 + math.radians(360 / n * 0.45)
                rd.polygon([(D / 2, D / 2), (D / 2 + D * math.cos(a0), D / 2 + D * math.sin(a0)),
                            (D / 2 + D * math.cos(a1), D / 2 + D * math.sin(a1))], fill=255)
            fade = Image.new("L", (D, D), 0); fd = ImageDraw.Draw(fade)
            for k in range(40, 0, -1):
                r = D * 0.5 * k / 40
                fd.ellipse([D / 2 - r, D / 2 - r, D / 2 + r, D / 2 + r], fill=int(255 * (1 - k / 40) * (0.25 + 0.06 * i_)))
            rays = ImageChops.multiply(rays, fade)
            lay = Image.new("RGBA", (D, D), tuple(min(255, v + 60) for v in c) + (0,)); lay.putalpha(rays); img.alpha_composite(lay)
        # 3. halftone dots, bottom-right corner (the comic-print motif used on panels)
        dots = Image.new("L", (D, D), 0); dd = ImageDraw.Draw(dots)
        step = D / 22
        for gy in range(23):
            for gx in range(23):
                x, y = gx * step, gy * step
                t = ((x + y) / (2 * D) - 0.5) * 2
                if t <= 0: continue
                r = step * 0.42 * t
                dd.ellipse([x - r, y - r, x + r, y + r], fill=int(110 + 40 * (i_ / 4)))
        lay = Image.new("RGBA", (D, D), c + (0,)); lay.putalpha(dots); img.alpha_composite(lay)
        # 4. sparkles for epic + legendary
        if name in ("Epic", "Legendary"):
            sp = ImageDraw.Draw(img)
            for (x, y, r) in ((0.2, 0.22, 0.05), (0.8, 0.3, 0.035), (0.75, 0.82, 0.04), (0.18, 0.75, 0.03)):
                sp.polygon([(px * 1, py) for px, py in [(p[0] * 1, p[1]) for p in star(x * D, y * D, r * D, r * D * 0.22, 4)]],
                           fill=(255, 255, 255, 170))
        img.resize((U, U), Image.LANCZOS).save(os.path.join(OUT, f"T_UI_RarityDecal_{name}.png"))

# ------------------------------------------------------------------ missing Uncommon frame (matches T_UI_Rarity_* set)

def make_uncommon_frame(rare_png):
    import colorsys
    src = Image.open(rare_png).convert("RGBA")
    out = Image.new("RGBA", src.size)
    px = src.load(); po = out.load()
    for y in range(src.height):
        for x in range(src.width):
            r, g, b, a = px[x, y]
            h, l, s_ = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
            if s_ > 0.25 and 0.5 < h < 0.75:   # blues -> green
                h = 0.39
            r2, g2, b2 = colorsys.hls_to_rgb(h, l, s_)
            po[x, y] = (int(r2 * 255), int(g2 * 255), int(b2 * 255), a)
    # replace the diamond glyph with a hexagon (shape cue for colour-blind players)
    S2 = 8
    big = out.resize((out.width * S2, out.height * S2), Image.NEAREST)
    d = ImageDraw.Draw(big)
    cx, cy = 18 * S2, 18 * S2
    d.polygon(ngon(cx, cy, 12.5 * S2, 6, 0), fill=(11, 20, 40, 255))
    d.polygon(ngon(cx, cy, 9.5 * S2, 6, 0), fill=GREEN + (255,))
    big.resize(out.size, Image.LANCZOS).save(os.path.join(OUT, "T_UI_Rarity_Uncommon.png"))


if __name__ == "__main__":
    make_icons()
    make_decals()
    if len(sys.argv) > 2:
        make_uncommon_frame(sys.argv[2])
    print(len(ICONS), "icons")
