"""Original UI sound set for the superhero RPG UI (all synthesised from scratch)."""
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
import os

SR = 44100
OUT = os.path.join(os.path.dirname(__file__), "out")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)


def t(d):
    return np.linspace(0, d, int(SR * d), endpoint=False)


def env(n, a=0.002, r=None, curve=4.0):
    """Fast attack, exponential release."""
    x = np.ones(n)
    na = max(1, int(a * SR))
    x[:na] = np.linspace(0, 1, na)
    tail = np.linspace(0, 1, n - na)
    x[na:] = np.exp(-curve * tail)
    return x


def sine(f, d, phase=0.0):
    tt = t(d)
    if callable(f):
        ph = 2 * np.pi * np.cumsum(f(tt)) / SR
        return np.sin(ph + phase)
    return np.sin(2 * np.pi * f * tt + phase)


def tri(f, d):
    tt = t(d)
    return 2 * np.abs(2 * ((tt * f) % 1) - 1) - 1


def square(f, d):
    return np.sign(sine(f, d))


def noise(d):
    return rng.uniform(-1, 1, int(SR * d))


def bp(x, lo, hi, order=2):
    sos = butter(order, [lo, hi], btype="band", fs=SR, output="sos")
    return sosfilt(sos, x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, btype="low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, btype="high", fs=SR, output="sos"), x)


def place(buf, sig, at):
    i = int(at * SR)
    end = min(len(buf), i + len(sig))
    buf[i:end] += sig[: end - i]
    return buf


def echo(x, delay=0.12, fb=0.35, taps=4):
    out = np.copy(x)
    pad = np.zeros(int(SR * delay * taps))
    out = np.concatenate([out, pad])
    for k in range(1, taps + 1):
        d = int(SR * delay * k)
        out[d:d + len(x)] += x * (fb ** k)
    return out


def finish(x, name, peak_db=-3.0, fade_ms=8):
    x = x - np.mean(x)
    n = int(SR * fade_ms / 1000)
    if n and len(x) > n:
        x[-n:] *= np.linspace(1, 0, n)
    peak = np.max(np.abs(x)) or 1
    x = x / peak * (10 ** (peak_db / 20))
    wavfile.write(os.path.join(OUT, name + ".wav"), SR, (x * 32767).astype(np.int16))


# 1. Hover - tiny soft tick
d = 0.045
x = sine(2600, d) * env(int(SR * d), 0.001, curve=9) * 0.6
x += hp(noise(d), 4000) * env(int(SR * d), 0.0005, curve=30) * 0.25
finish(x, "SFX_UI_Hover", peak_db=-12)

# 2. Click - punchy confirm
d = 0.09
x = sine(lambda tt: 1400 - 7000 * tt, d) * env(int(SR * d), 0.001, curve=7)
x += bp(noise(d), 1500, 6000) * env(int(SR * d), 0.0005, curve=40) * 0.5
finish(x, "SFX_UI_Click", peak_db=-6)

# 3. Tab switch - quick rising "tik-tik"
buf = np.zeros(int(SR * 0.16))
for at, f in [(0.0, 1100), (0.055, 1650)]:
    s = sine(f, 0.06) * env(int(SR * 0.06), 0.001, curve=8)
    s += bp(noise(0.06), 3000, 8000) * env(int(SR * 0.06), 0.0005, curve=35) * 0.3
    place(buf, s, at)
finish(buf, "SFX_UI_TabSwitch", peak_db=-7)

# 4. Menu open - rising whoosh + soft power chord swell
d = 0.45
tt = t(d)
sweep = np.zeros_like(tt)
nz = noise(d)
# moving band-pass by blocks
blocks = 30
for i in range(blocks):
    a, b2 = int(i * len(tt) / blocks), int((i + 1) * len(tt) / blocks)
    fc = 400 + 3600 * (i / blocks) ** 1.5
    sweep[a:b2] = bp(nz, fc * 0.7, fc * 1.3)[a:b2]
shape = np.sin(np.pi * np.clip(tt / d, 0, 1)) ** 1.5
x = sweep * shape * 0.8
chord = sum(sine(f, d) for f in (220, 330, 440, 660)) / 4
x += chord * (np.clip(tt / 0.25, 0, 1) * np.exp(-3 * np.clip(tt - 0.25, 0, None))) * 0.5
finish(x, "SFX_UI_MenuOpen", peak_db=-5)

# 5. Menu close - falling whoosh + soft low thump
d = 0.35
tt = t(d)
nz = noise(d)
sweep = np.zeros_like(tt)
for i in range(blocks):
    a, b2 = int(i * len(tt) / blocks), int((i + 1) * len(tt) / blocks)
    fc = 3500 - 3100 * (i / blocks) ** 0.8
    sweep[a:b2] = bp(nz, fc * 0.7, fc * 1.3)[a:b2]
x = sweep * np.sin(np.pi * tt / d) ** 1.5 * 0.8
x += sine(lambda q: 160 - 200 * q, d) * env(len(tt), 0.003, curve=10) * 0.6
finish(x, "SFX_UI_MenuClose", peak_db=-5)

# 6. Buy - bright two-tone coin
buf = np.zeros(int(SR * 0.6))
for at, f in [(0.0, 988), (0.075, 1319)]:
    dd = 0.5
    s = (sine(f, dd) + 0.45 * sine(f * 2.76, dd) + 0.25 * sine(f * 5.4, dd)) * env(int(SR * dd), 0.001, curve=6)
    place(buf, s, at)
finish(buf, "SFX_UI_Buy", peak_db=-5)

# 7. Craft success - rising heroic arpeggio + shimmer
buf = np.zeros(int(SR * 1.0))
notes = [523.25, 659.25, 783.99, 1046.5]
for i, f in enumerate(notes):
    dd = 0.55
    s = (tri(f, dd) * 0.7 + sine(f * 2, dd) * 0.25) * env(int(SR * dd), 0.003, curve=5)
    place(buf, s, i * 0.07)
sh = hp(noise(0.7), 6000) * env(int(SR * 0.7), 0.05, curve=4) * 0.15
place(buf, sh, 0.21)
finish(buf, "SFX_UI_CraftSuccess", peak_db=-4)

# 8. Error / denied - low buzzy double bump
buf = np.zeros(int(SR * 0.32))
for at in (0.0, 0.13):
    dd = 0.11
    s = lp(square(175, dd), 1800) * env(int(SR * dd), 0.002, curve=5)
    place(buf, s, at)
finish(buf, "SFX_UI_Error", peak_db=-7)

# 9. Waypoint ping - sonar ping with echo
dd = 0.45
s = (sine(1760, dd) + 0.3 * sine(3520, dd)) * env(int(SR * dd), 0.001, curve=7)
x = echo(s, delay=0.14, fb=0.32, taps=3)
finish(x, "SFX_UI_WaypointPing", peak_db=-5)

# 10. Ultimate ready - power-up sweep into bright chord
d = 1.3
tt = t(d)
rise = sine(lambda q: 200 + 900 * (np.clip(q / 0.45, 0, 1) ** 2), d)
rise *= np.clip(tt / 0.45, 0, 1) * (tt < 0.5)
x = rise * 0.5
chord = np.zeros_like(tt)
for f in (440, 554.37, 659.25, 880):
    chord += sine(f, d) + 0.3 * sine(f * 2, d)
cenv = np.where(tt >= 0.45, np.exp(-2.5 * (tt - 0.45)), 0)
x += chord / 4 * cenv * 0.9
spark = hp(noise(d), 7000) * cenv * 0.12
x += spark
finish(x, "SFX_UI_UltimateReady", peak_db=-4)

# 11. Equip - chunky mechanical clack
d = 0.18
x = bp(noise(d), 600, 3000, 3) * env(int(SR * d), 0.0005, curve=25)
x += sine(lambda q: 300 - 900 * q, d) * env(int(SR * d), 0.001, curve=14) * 0.8
buf = np.zeros(int(SR * 0.22))
place(buf, x, 0)
place(buf, bp(noise(0.05), 2000, 7000) * env(int(SR * 0.05), 0.0005, curve=30) * 0.5, 0.06)
finish(buf, "SFX_UI_Equip", peak_db=-6)

# 12. Notification - soft two-note alert (quest/toast)
buf = np.zeros(int(SR * 0.5))
for at, f in [(0.0, 880), (0.1, 1174.66)]:
    dd = 0.35
    place(buf, (sine(f, dd) + 0.2 * sine(f * 3, dd)) * env(int(SR * dd), 0.004, curve=6), at)
finish(buf, "SFX_UI_Notify", peak_db=-6)

print(sorted(os.listdir(OUT)))
