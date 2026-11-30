"""Sound effects for the v3 film (shot times from colab/colab_pack/shots.json). All synthesised, original.

usage: python build_sfx_v3.py <out.wav>
"""
import json
import os
import sys

import numpy as np
import soundfile as sf
from scipy import signal

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pack = json.load(open(os.path.join(HERE, "colab/colab_pack/shots.json"), encoding="utf8"))
SH = {s["id"]: (s["t0"], s["t1"]) for s in pack["shots"]}
TOTAL = pack["total_seconds"]
SR = 48000
N = int(TOTAL * SR)
t = np.arange(N) / SR
rng = np.random.default_rng(33)
out = np.zeros((N, 2), np.float32)


def band(x, lo, hi, order=4):
    return signal.sosfilt(signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x)


def lowp(x, f, order=4):
    return signal.sosfilt(signal.butter(order, f, btype="low", fs=SR, output="sos"), x)


def place(sig, at, gain=1.0, pan=0.0):
    a = int(at * SR)
    b = min(N, a + len(sig))
    if b > a:
        out[a:b, 0] += sig[: b - a] * gain * np.cos((pan + 1) * np.pi / 4)
        out[a:b, 1] += sig[: b - a] * gain * np.sin((pan + 1) * np.pi / 4)


def level(points):
    xs, ys = zip(*points)
    return np.interp(t, xs, ys).astype(np.float32)


def shot_level(ids, high, low):
    pts = [(0, low)]
    for i in ids:
        a, b = SH[i]
        pts += [(a - 0.6, low), (a + 0.4, high), (b - 0.4, high), (b + 0.6, low)]
    pts.append((TOTAL, low))
    pts.sort()
    return level(pts)


# ocean: swell + wash, loud on the sea shots, quiet elsewhere, silent under the AI blessing clip (it has its own)
swell = 0.55 + 0.45 * (0.6 * np.sin(2 * np.pi * t / 7.3) + 0.4 * np.sin(2 * np.pi * t / 11.1 + 1.3))
crest = np.clip(np.sin(2 * np.pi * t / 7.3 - 0.6), 0, 1) ** 3
ocean = (lowp(rng.standard_normal(N), 380) * 0.9 + 0.55 * band(rng.standard_normal(N), 1500, 7000) * (0.25 + crest)) * swell
lv = shot_level(["s01_ocean", "s03_sea_lanka", "s08_bridge_grows", "s12_squirrel_water", "s15_repeat_water",
                 "s21_rama_turns", "s24_sunset"], 0.85, 0.28)
a, b = SH["s22_blessing_existing"]
lv *= np.clip(np.abs(t - (a + b) / 2) - (b - a) / 2 + 0.8, 0, 1)
o = ocean * lv * 0.09
out[:, 0] += o
out[:, 1] += np.roll(o, 900)
out += (band(rng.standard_normal(N), 250, 1400, 2) * (0.6 + 0.4 * np.sin(2 * np.pi * t / 13)) * 0.022)[:, None]


def thump(f0=70, dur=0.35):
    k = np.arange(int(dur * SR)) / SR
    return (np.sin(2 * np.pi * (f0 * k - 20 * k * k)) * np.exp(-k * 14)
            + lowp(rng.standard_normal(len(k)), 2500) * np.exp(-k * 60) * 0.4).astype(np.float32)


def stone_drop():
    k = np.arange(int(1.6 * SR)) / SR
    return (np.sin(2 * np.pi * (48 * k - 8 * k * k)) * np.exp(-k * 4.5)
            + band(rng.standard_normal(len(k)), 300, 3000) * np.exp(-k * 18) * 0.6).astype(np.float32)


def splash(size=1.0, dur=0.9):
    k = np.arange(int(dur * SR)) / SR
    body = band(rng.standard_normal(len(k)), 600, 9000) * np.minimum(1, k / 0.012) * np.exp(-k * (5 / size))
    drops = np.zeros(len(k))
    for _ in range(int(14 * size)):
        p = rng.integers(int(0.05 * SR), len(k) - 2000)
        kk = np.arange(1500) / SR
        drops[p:p + 1500] += np.sin(2 * np.pi * rng.uniform(900, 2600) * kk * (1 + 3 * kk)) * np.exp(-kk * 70) * 0.3
    return ((body + drops) * size).astype(np.float32)


def rustle(dur):
    k = np.arange(int(dur * SR)) / SR
    grains = (rng.random(len(k)) < 0.004).astype(float) * rng.uniform(0.3, 1, len(k))
    shape = np.minimum(1, k / 0.2) * np.minimum(1, (dur - k) / 0.3) * (0.6 + 0.4 * np.sin(2 * np.pi * k * 1.7))
    return (band(grains + 0.08 * rng.standard_normal(len(k)), 2500, 11000) * shape).astype(np.float32)


def bell(dur=7.0, f=392.0):
    k = np.arange(int(dur * SR)) / SR
    s = sum(amp * np.sin(2 * np.pi * f * r * k + rng.uniform(0, 6)) * np.exp(-k * d)
            for r, amp, d in [(0.5, 0.5, 0.6), (1, 1, 0.8), (1.19, 0.5, 1.1), (1.56, 0.35, 1.5), (2.0, 0.3, 1.9),
                              (2.74, 0.18, 2.6), (3.76, 0.1, 3.4)])
    return (s * (1 + 0.08 * np.sin(2 * np.pi * 3.1 * k)) * np.minimum(1, k / 0.004)).astype(np.float32)


for sid, rate, g in [("s04_army_ready", 5.5, 0.05), ("s05_hanuman_lifts", 3.0, 0.04), ("s06_vanaras_carry", 6.5, 0.06),
                     ("s07_stones_splash", 5.0, 0.05), ("s18_vanaras_laugh", 2.5, 0.03)]:
    a, b = SH[sid]
    x = a
    while x < b:
        place(thump(rng.uniform(55, 90)), x, g * rng.uniform(0.6, 1), rng.uniform(-0.6, 0.6))
        x += rng.exponential(1 / rate)
a, b = SH["s05_hanuman_lifts"]
place(stone_drop()[: int(0.9 * SR)], a + 1.5, 0.25)  # the boulder is gripped and lifted
a, b = SH["s07_stones_splash"]
for at in (a + 0.8, a + 2.0, a + 3.0):
    place(stone_drop(), at, 0.35)
    place(splash(1.6, 1.4), at + 0.08, 0.15)
a, b = SH["s08_bridge_grows"]
for at in (a + 0.7, a + 2.2, a + 3.6):
    place(stone_drop()[: int(0.8 * SR)], at, 0.18, 0.3)
    place(splash(1.0), at + 0.05, 0.08, 0.3)
for sid in ("s12_squirrel_water", "s15_repeat_water"):
    a, b = SH[sid]
    x = a + 0.2
    while x < b - 0.3:
        place(splash(0.45, 0.5), x, 0.12, rng.uniform(-0.3, 0.3))
        x += rng.uniform(0.45, 0.9)
for sid, g in [("s13_squirrel_sand", 0.16), ("s14_squirrel_shakes", 0.14), ("s16_repeat_sand", 0.16),
               ("s17_keeps_helping", 0.1), ("s19_squirrel_continues", 0.1)]:
    a, b = SH[sid]
    place(rustle(b - a), a, g, 0.15)
end = SH["s24_sunset"][0]
place(bell(), 157.3, 0.09, -0.15)
place(bell(6.0, 293.66), 159.4, 0.05, 0.2)

out *= 0.5 / max(1e-6, np.abs(out).max())
out *= (np.minimum(1, t / 1.0) * np.minimum(1, (TOTAL - t) / 2.5))[:, None].astype(np.float32)
sf.write(sys.argv[1], out, SR)
print("wrote", sys.argv[1], round(N / SR, 2), "s")
