"""Original ability sounds (synthesised from scratch). Uses helpers from make_sfx.py."""
import os, sys
sys.argv = [sys.argv[0]]
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, "make_sfx.py")).read().split("# 1. Hover")[0]
exec(src)
OUT = os.path.join(here, "out_ability")
os.makedirs(OUT, exist_ok=True)


def save(x, name, peak_db=-3.0):
    global OUT
    x = x - np.mean(x)
    n = int(SR * 0.01)
    x[-n:] *= np.linspace(1, 0, n)
    x = x / (np.max(np.abs(x)) or 1) * (10 ** (peak_db / 20))
    wavfile.write(os.path.join(OUT, name + ".wav"), SR, (x * 32767).astype(np.int16))


# Q - Blast: energy charge-zap + punchy release
d = 0.6
tt = t(d)
zap = sine(lambda q: 1800 * np.exp(-6 * q) + 120, d) * env(len(tt), 0.002, curve=5)
crack = bp(noise(d), 800, 7000, 3) * env(len(tt), 0.001, curve=14)
body = lp(noise(d), 400) * env(len(tt), 0.002, curve=6) * 1.5
x = zap * 0.8 + crack * 0.7 + body * 0.6
save(x, "SFX_Ability_Blast")

# W - Shield up: rising shimmer + resonant hum
d = 0.9
tt = t(d)
hum = sum(sine(f, d) for f in (196, 293.66, 392)) / 3
hum *= np.clip(tt / 0.15, 0, 1) * np.exp(-2.2 * np.clip(tt - 0.15, 0, None))
shimmer = sine(lambda q: 900 + 1600 * np.clip(q / 0.35, 0, 1), d)
shimmer *= (1 + 0.5 * np.sin(2 * np.pi * 24 * tt)) * np.clip(tt / 0.05, 0, 1) * np.exp(-4 * tt)
glass = hp(noise(d), 5000) * np.exp(-6 * tt) * 0.25
save(hum * 0.8 + shimmer * 0.5 + glass, "SFX_Ability_Shield")

# E - Weaken debuff: downward warble, dark and wobbly
d = 0.8
tt = t(d)
wob = 1 + 0.08 * np.sin(2 * np.pi * 9 * tt)
x = sine(lambda q: (520 - 380 * (q / d)) * (1 + 0.08 * np.sin(2 * np.pi * 9 * q)), d)
x = lp(np.sign(x) * np.abs(x) ** 0.6, 2200) * env(len(tt), 0.01, curve=3)
x += bp(noise(d), 200, 900) * env(len(tt), 0.01, curve=4) * 0.5
save(x, "SFX_Ability_Weaken")

# R - Ultimate: big charge then heavy boom with tail
d = 1.8
tt = t(d)
charge = sine(lambda q: 150 + 700 * np.clip(q / 0.5, 0, 1) ** 2, d) * np.clip(tt / 0.5, 0, 1) * (tt < 0.52)
charge += hp(noise(d), 3000) * np.clip(tt / 0.5, 0, 1) * (tt < 0.52) * 0.3
after = np.clip(tt - 0.5, 0, None)
boom = sine(lambda q: 30 + 90 * np.exp(-8 * np.clip(q - 0.5, 0, None)), d) * np.exp(-3 * after) * (tt >= 0.5)
blast = lp(noise(d), 1500) * np.exp(-4 * after) * (tt >= 0.5)
sparkle = hp(noise(d), 6000) * np.exp(-2.5 * after) * (tt >= 0.5) * 0.25
x = charge * 0.5 + boom * 1.2 + blast * 0.9 + sparkle
save(x, "SFX_Ability_Ultimate", peak_db=-2)

# Ready - small bright "ding" when a normal ability comes off cooldown
d = 0.35
s = (sine(1568, d) + 0.35 * sine(3136, d)) * env(int(SR * d), 0.002, curve=8)
save(s, "SFX_Ability_Ready", peak_db=-10)

print(sorted(os.listdir(OUT)))
