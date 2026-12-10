"""Superhero comic-style ground decals for the four hero abilities (+ cast telegraph).

Q  Blast      - orange/yellow comic impact burst with speed lines
W  Shield Up  - cyan hex-plate barrier ring
E  Weaken     - purple jagged debuff zone with inward chevrons and cracks
R  Ultimate   - gold/red mega starburst with sunburst rays and hero star
Telegraph     - white dashed targeting ring, tinted per ability in the material
"""
import math, os, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops

OUT = sys.argv[1] if len(sys.argv) > 1 else "decals"
os.makedirs(OUT, exist_ok=True)
S = 2048            # work size (downsampled to 1024)
C = S / 2
INK = (12, 12, 16, 255)
HEALTH = (242, 98, 46); GOLD = (242, 206, 27); STAM = (0, 194, 255); MANA = (157, 78, 221)
WHITE = (255, 255, 255); RED = (220, 40, 40); BLUE = (7, 98, 217)


def new():
    return Image.new("RGBA", (S, S), (0, 0, 0, 0))


def mask():
    return Image.new("L", (S, S), 0)


def paste(img, col, m):
    img.paste(Image.new("RGBA", (S, S), col if len(col) == 4 else col + (255,)), mask=m)


def ink_of(m, w):
    big = m.filter(ImageFilter.MaxFilter(w | 1))
    return ImageChops.subtract(big, m)


def burst(n, r_out, r_in, jitter=0.0, rot=0.0, seed=1):
    rnd = random.Random(seed)
    p = []
    for i in range(n * 2):
        a = math.radians(rot + i * 180 / n)
        r = (r_out if i % 2 == 0 else r_in) * (1 + rnd.uniform(-jitter, jitter))
        p.append((C + r * math.cos(a), C + r * math.sin(a)))
    return p


def disk(m, r, fill=255):
    ImageDraw.Draw(m).ellipse([C - r, C - r, C + r, C + r], fill=fill)


def ring(r_out, r_in):
    m = mask(); disk(m, r_out); disk(m, r_in, 0); return m


def halftone_radial(r0, r1, step=34, invert=False):
    """Dots whose size grows from r0 to r1 (Ben-Day falloff)."""
    m = mask(); d = ImageDraw.Draw(m)
    for gy in range(0, S, step):
        off = step // 2 if (gy // step) % 2 else 0
        for gx in range(off, S, step):
            r = math.hypot(gx - C, gy - C)
            if r < r0 or r > r1:
                continue
            t = (r - r0) / (r1 - r0)
            if invert:
                t = 1 - t
            rad = step * 0.48 * t
            if rad > 1:
                d.ellipse([gx - rad, gy - rad, gx + rad, gy + rad], fill=255)
    return m


def soft_edge(img, r_fade0, r_fade1):
    """Fade the whole decal out towards its border so it never shows a hard square."""
    m = mask(); d = ImageDraw.Draw(m)
    for k in range(80, 0, -1):
        r = r_fade0 + (r_fade1 - r_fade0) * k / 80
        d.ellipse([C - r, C - r, C + r, C + r], fill=int(255 * (1 - k / 80)))
    disk(m, r_fade0, 255)
    a = ImageChops.multiply(img.getchannel("A"), m)
    img.putalpha(a)
    return img


def save(img, name):
    img.resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, name + ".png"))


# ------------------------------------------------------------------ Q  Blast
def q_blast():
    img = new()
    paste(img, HEALTH + (110,), halftone_radial(C * 0.35, C * 0.98, step=40, invert=True))
    # speed lines
    lines = mask(); d = ImageDraw.Draw(lines)
    for i in range(36):
        a = math.radians(i * 10 + 3)
        r0, r1 = C * 0.62, C * (0.86 + 0.1 * (i % 3) / 2)
        d.line([(C + r0 * math.cos(a), C + r0 * math.sin(a)), (C + r1 * math.cos(a), C + r1 * math.sin(a))], fill=255, width=14)
    paste(img, INK, lines)
    outer = mask(); ImageDraw.Draw(outer).polygon(burst(14, C * 0.74, C * 0.46, 0.12, 0, 7), fill=255)
    paste(img, INK, outer.filter(ImageFilter.MaxFilter(29)))
    paste(img, HEALTH, outer)
    inner = mask(); ImageDraw.Draw(inner).polygon(burst(12, C * 0.48, C * 0.3, 0.1, 15, 3), fill=255)
    paste(img, INK, ink_of(inner, 17))
    paste(img, GOLD, inner)
    paste(img, (255, 236, 160), halftone_radial(C * 0.12, C * 0.42, step=26))
    core = mask(); disk(core, C * 0.16); paste(img, WHITE, core)
    paste(img, INK, ink_of(core, 13))
    save(soft_edge(img, C * 0.9, C), "T_Decal_Q_Blast")


# ------------------------------------------------------------------ W  Shield
def w_shield():
    img = new()
    # faint hex grid inside, fading toward the centre
    grid = mask(); d = ImageDraw.Draw(grid)
    hs = 70
    for row in range(-16, 17):
        for col in range(-16, 17):
            x = C + col * hs * 1.5
            y = C + row * hs * math.sqrt(3) + (hs * math.sqrt(3) / 2 if col % 2 else 0)
            if math.hypot(x - C, y - C) > C * 0.74:
                continue
            pts = [(x + hs * math.cos(math.radians(60 * k)), y + hs * math.sin(math.radians(60 * k))) for k in range(6)]
            d.line(pts + [pts[0]], fill=255, width=6)
    g = mask(); dd = ImageDraw.Draw(g)
    for k in range(60, 0, -1):
        r = C * 0.76 * k / 60
        dd.ellipse([C - r, C - r, C + r, C + r], fill=int(220 * (k / 60) ** 1.6))
    paste(img, STAM + (255,), ImageChops.multiply(grid, g))
    paste(img, STAM + (90,), halftone_radial(C * 0.4, C * 0.76, step=34))
    # barrier ring
    band = ring(C * 0.93, C * 0.78)
    paste(img, INK, band.filter(ImageFilter.MaxFilter(25)))
    paste(img, BLUE, band)
    # hex plates on the ring
    plates = mask(); d = ImageDraw.Draw(plates)
    for i in range(12):
        a = math.radians(i * 30)
        x, y = C + C * 0.855 * math.cos(a), C + C * 0.855 * math.sin(a)
        r = C * 0.085
        d.polygon([(x + r * math.cos(math.radians(60 * k + i * 30)), y + r * math.sin(math.radians(60 * k + i * 30))) for k in range(6)], fill=255)
    paste(img, INK, ink_of(plates, 15))
    paste(img, STAM, plates)
    shine = mask(); d = ImageDraw.Draw(shine)
    d.arc([C - C * 0.9, C - C * 0.9, C + C * 0.9, C + C * 0.9], 200, 250, fill=255, width=18)
    paste(img, WHITE + (220,), shine)
    save(soft_edge(img, C * 0.95, C), "T_Decal_W_Shield")


# ------------------------------------------------------------------ E  Weaken
def e_weaken():
    img = new()
    paste(img, MANA + (120,), halftone_radial(C * 0.1, C * 0.86, step=36))
    # cracks from the centre
    cr = mask(); d = ImageDraw.Draw(cr); rnd = random.Random(4)
    for i in range(9):
        a = math.radians(i * 40 + rnd.uniform(-12, 12)); pts = [(C, C)]
        r = 0
        while r < C * 0.78:
            r += rnd.uniform(60, 120); a += math.radians(rnd.uniform(-18, 18))
            pts.append((C + r * math.cos(a), C + r * math.sin(a)))
        d.line(pts, fill=255, width=12, joint="curve")
    paste(img, INK, cr)
    # inward-pointing chevrons (debuff)
    ch = mask(); d = ImageDraw.Draw(ch)
    for i in range(8):
        a = math.radians(i * 45 + 22.5)
        for k, rr in enumerate((0.66, 0.56)):
            r = C * rr; w = C * 0.09; t = C * 0.05
            tip = (C + (r - w) * math.cos(a), C + (r - w) * math.sin(a))
            l = (C + r * math.cos(a) + w * math.cos(a + math.pi / 2), C + r * math.sin(a) + w * math.sin(a + math.pi / 2))
            rgt = (C + r * math.cos(a) - w * math.cos(a + math.pi / 2), C + r * math.sin(a) - w * math.sin(a + math.pi / 2))
            l2 = (l[0] + t * math.cos(a), l[1] + t * math.sin(a)); r2 = (rgt[0] + t * math.cos(a), rgt[1] + t * math.sin(a))
            tip2 = (tip[0] + t * math.cos(a), tip[1] + t * math.sin(a))
            d.polygon([l, tip, rgt, r2, tip2, l2], fill=255)
    paste(img, INK, ink_of(ch, 15))
    paste(img, (205, 160, 255), ch)
    # jagged saw-tooth outer ring
    saw = mask(); d = ImageDraw.Draw(saw)
    outer = [(C + C * 0.95 * math.cos(math.radians(a)), C + C * 0.95 * math.sin(math.radians(a))) for a in range(0, 360, 2)]
    d.polygon(outer, fill=255)
    teeth = burst(40, C * 0.9, C * 0.8, 0.0, 0, 1)
    d.polygon(teeth, fill=0)
    paste(img, INK, saw.filter(ImageFilter.MaxFilter(21)))
    paste(img, MANA, saw)
    save(soft_edge(img, C * 0.96, C), "T_Decal_E_Weaken")


# ------------------------------------------------------------------ R  Ultimate
def r_ultimate():
    img = new()
    rays = mask(); d = ImageDraw.Draw(rays)
    for i in range(24):
        a0 = math.radians(i * 15); a1 = a0 + math.radians(7)
        d.polygon([(C, C), (C + S * math.cos(a0), C + S * math.sin(a0)), (C + S * math.cos(a1), C + S * math.sin(a1))], fill=255)
    paste(img, GOLD + (150,), ImageChops.multiply(rays, ring(C * 0.98, C * 0.3)))
    paste(img, RED + (120,), halftone_radial(C * 0.3, C * 0.98, step=42, invert=True))
    for r_o, r_i, col in ((C * 0.97, C * 0.92, GOLD), (C * 0.86, C * 0.83, RED)):
        rg = ring(r_o, r_i); paste(img, INK, rg.filter(ImageFilter.MaxFilter(15))); paste(img, col, rg)
    big = mask(); ImageDraw.Draw(big).polygon(burst(20, C * 0.72, C * 0.5, 0.08, 0, 11), fill=255)
    paste(img, INK, big.filter(ImageFilter.MaxFilter(31)))
    paste(img, RED, big)
    mid = mask(); ImageDraw.Draw(mid).polygon(burst(16, C * 0.52, C * 0.36, 0.06, 11, 5), fill=255)
    paste(img, INK, ink_of(mid, 19))
    paste(img, GOLD, mid)
    paste(img, (255, 240, 170), halftone_radial(C * 0.15, C * 0.45, step=28))
    star = mask(); pts = []
    for i in range(10):
        r = C * (0.27 if i % 2 == 0 else 0.11); a = math.radians(-90 + i * 36)
        pts.append((C + r * math.cos(a), C + r * math.sin(a)))
    ImageDraw.Draw(star).polygon(pts, fill=255)
    paste(img, INK, star.filter(ImageFilter.MaxFilter(23)))
    paste(img, WHITE, star)
    save(soft_edge(img, C * 0.97, C), "T_Decal_R_Ultimate")


# ------------------------------------------------------------------ Telegraph (white, tinted in material)
def telegraph():
    img = new()
    paste(img, WHITE + (70,), halftone_radial(C * 0.5, C * 0.9, step=36))
    dash = mask(); d = ImageDraw.Draw(dash)
    for i in range(24):
        a0 = i * 15 + 2; d.arc([C - C * 0.93, C - C * 0.93, C + C * 0.93, C + C * 0.93], a0, a0 + 10, fill=255, width=44)
    paste(img, INK, dash.filter(ImageFilter.MaxFilter(17)))
    paste(img, WHITE, dash)
    thin = ring(C * 0.8, C * 0.78)
    paste(img, WHITE + (200,), thin)
    ticks = mask(); d = ImageDraw.Draw(ticks)
    for i in range(4):
        a = math.radians(i * 90 + 45)
        d.line([(C + C * 0.62 * math.cos(a), C + C * 0.62 * math.sin(a)), (C + C * 0.74 * math.cos(a), C + C * 0.74 * math.sin(a))], fill=255, width=22)
    paste(img, INK, ticks.filter(ImageFilter.MaxFilter(11)))
    paste(img, WHITE, ticks)
    save(soft_edge(img, C * 0.97, C), "T_Decal_Telegraph")


if __name__ == "__main__":
    q_blast(); w_shield(); e_weaken(); r_ultimate(); telegraph()
    print("done")
