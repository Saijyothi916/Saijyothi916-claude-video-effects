"""Synthesised environmental sound effects for the 2:33 timeline (all original, made in code).

usage: python build_sfx.py <out.wav>
Ocean waves, wind, army footsteps, stone thuds + splashes, small squirrel splashes, sand rustles and a
temple bell, placed on the shot times used by animate_scenes.py. Scene 5 (the AI clip) uses the clip's own
ambience, so this bed is quiet there.
"""
import sys

import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000
TOTAL = 153.0033
N = int(TOTAL * SR)
t = np.arange(N) / SR
rng = np.random.default_rng(21)
out = np.zeros((N, 2), np.float32)


def env_curve(points):
    """Piecewise-linear level over the film: [(time, level), ...]."""
    xs, ys = zip(*points)
    return np.interp(t, xs, ys).astype(np.float32)


def band(x, lo, hi, order=4):
    sos = signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def lowp(x, f, order=4):
    return signal.sosfilt(signal.butter(order, f, btype="low", fs=SR, output="sos"), x)


def place(sig, at, gain=1.0, pan=0.0):
    a = int(at * SR)
    b = min(N, a + len(sig))
    if b <= a:
        return
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    out[a:b, 0] += sig[: b - a] * gain * l
    out[a:b, 1] += sig[: b - a] * gain * r


# ---- ocean: rumbling swell + hissing wash on each wave ----
swell = 0.55 + 0.45 * (0.6 * np.sin(2 * np.pi * t / 7.3) + 0.4 * np.sin(2 * np.pi * t / 11.1 + 1.3))
rumble = lowp(rng.standard_normal(N), 380) * 0.9
crest = np.clip(np.sin(2 * np.pi * t / 7.3 - 0.6), 0, 1) ** 3
wash = band(rng.standard_normal(N), 1500, 7000) * (0.25 + crest)
ocean = (rumble + 0.55 * wash) * swell
ocean_level = env_curve([(0, 0.25), (8.0, 0.35), (9.0, 0.85), (15.0, 0.85), (16.0, 0.3), (28, 0.35), (33.6, 0.55),
                         (37, 0.55), (38, 0.2), (54, 0.2), (55, 0.6), (60.5, 0.6), (61, 0.2), (70, 0.55), (72.8, 0.55),
                         (73.2, 0.2), (80.5, 0.3), (90, 0.3), (100.3, 0.25), (100.6, 0.0), (121.0, 0.0), (121.5, 0.2),
                         (137.2, 0.25), (138.5, 0.8), (150.5, 0.7), (153, 0.0)])
o = ocean * ocean_level * 0.09
out[:, 0] += o
out[:, 1] += np.roll(o, 900)  # a little width

# ---- wind ----
wind = band(rng.standard_normal(N), 250, 1400, 2) * (0.6 + 0.4 * np.sin(2 * np.pi * t / 13 + 0.5))
wl = env_curve([(0, 0.6), (100.3, 0.6), (100.6, 0), (121, 0), (121.5, 0.5), (153, 0.4)])
out += (wind * wl * 0.025)[:, None]


# ---- one-shots ----
def thump(f0=70, dur=0.35):
    k = np.arange(int(dur * SR)) / SR
    s = np.sin(2 * np.pi * (f0 * k - 20 * k * k)) * np.exp(-k * 14)
    click = lowp(rng.standard_normal(len(k)), 2500) * np.exp(-k * 60) * 0.4
    return (s + click).astype(np.float32)


def stone_drop():
    k = np.arange(int(1.6 * SR)) / SR
    boom = np.sin(2 * np.pi * (48 * k - 8 * k * k)) * np.exp(-k * 4.5)
    crack = band(rng.standard_normal(len(k)), 300, 3000) * np.exp(-k * 18) * 0.6
    return (boom + crack).astype(np.float32)


def splash(size=1.0, dur=0.9):
    k = np.arange(int(dur * SR)) / SR
    attack = np.minimum(1, k / 0.012)
    body = band(rng.standard_normal(len(k)), 600, 9000) * attack * np.exp(-k * (5 / size))
    drops = np.zeros(len(k))
    for _ in range(int(14 * size)):
        p = rng.integers(int(0.05 * SR), len(k) - 2000)
        f = rng.uniform(900, 2600)
        kk = np.arange(1500) / SR
        drops[p:p + 1500] += np.sin(2 * np.pi * f * kk * (1 + 3 * kk)) * np.exp(-kk * 70) * 0.3
    return ((body + drops) * size).astype(np.float32)


def rustle(dur):
    k = np.arange(int(dur * SR)) / SR
    grains = (rng.random(len(k)) < 0.004).astype(float) * rng.uniform(0.3, 1, len(k))
    g = band(grains + 0.08 * rng.standard_normal(len(k)), 2500, 11000)
    shape = np.minimum(1, k / 0.2) * np.minimum(1, (dur - k) / 0.3) * (0.6 + 0.4 * np.sin(2 * np.pi * k * 1.7))
    return (g * shape).astype(np.float32)


def bell(dur=7.0, f=392.0):
    k = np.arange(int(dur * SR)) / SR
    s = np.zeros(len(k))
    for ratio, amp, dec in [(0.5, 0.5, 0.6), (1, 1, 0.8), (1.19, 0.5, 1.1), (1.56, 0.35, 1.5), (2.0, 0.3, 1.9),
                            (2.74, 0.18, 2.6), (3.76, 0.1, 3.4)]:
        s += amp * np.sin(2 * np.pi * f * ratio * k + rng.uniform(0, 6)) * np.exp(-k * dec)
    s *= (1 + 0.08 * np.sin(2 * np.pi * 3.1 * k))  # gentle beating
    return (s * np.minimum(1, k / 0.004)).astype(np.float32)


# army footsteps (scene 1c, 2b, 4a)
for a, b, rate, g in [(15.3, 21.9, 5.5, 0.05), (28.2, 33.6, 6.5, 0.06), (80.5, 90.1, 3.0, 0.035)]:
    x = a
    while x < b:
        place(thump(rng.uniform(55, 90)), x, g * rng.uniform(0.6, 1.0), rng.uniform(-0.6, 0.6))
        x += rng.exponential(1 / rate)
# boulders landing (camera shakes in s2b and s3b), then splashes
for at, g in [(31.6, 0.5), (52.6, 0.42)]:
    place(stone_drop(), at, g)
    place(splash(1.6, 1.4), at + 0.08, 0.16)
# stones placed on the bridge (s2c)
for at in (34.0, 35.4, 36.4):
    place(stone_drop()[: int(0.8 * SR)], at, 0.18, 0.3)
    place(splash(1.0), at + 0.05, 0.08, 0.3)
# squirrel in the water (s3c, s3f)
for a, b in [(54.8, 60.4), (70.1, 72.6)]:
    x = a
    while x < b:
        place(splash(0.45, 0.5), x, 0.12, rng.uniform(-0.3, 0.3))
        x += rng.uniform(0.45, 0.9)
# sand (s3d, s3e, s3g, s3h, s4b)
for a, b, g in [(60.6, 64.0, 0.16), (64.0, 70.0, 0.11), (72.8, 75.9, 0.16), (75.9, 80.3, 0.09), (90.1, 94.0, 0.1)]:
    place(rustle(b - a), a, g, 0.15)
# temple bell after "Jai Shri Ram"
place(bell(), 146.7, 0.09, -0.15)
place(bell(6.0, 293.66), 148.9, 0.05, 0.2)

out *= 0.5 / max(1e-6, np.abs(out).max())
fade = np.minimum(1, t / 1.0) * np.minimum(1, (TOTAL - t) / 2.5)
out *= fade[:, None].astype(np.float32)
sf.write(sys.argv[1], out, SR)
print("wrote", sys.argv[1], round(N / SR, 2), "s")
