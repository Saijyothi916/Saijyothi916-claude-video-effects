"""Sound effects for the 1-minute reel (shot times from colab/reel_pack/shots.json). All synthesised, original.

usage: python build_sfx_reel.py <out.wav>
"""
import json
import os
import sys

import numpy as np
import soundfile as sf
from scipy import signal

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pack = json.load(open(os.path.join(HERE, os.environ.get("REEL_PACK", "colab/reel_pack"), "shots.json"), encoding="utf8"))
SH = {s["id"]: (s["t0"], s["t1"]) for s in pack["shots"]}
TOTAL = pack["total_seconds"]
SR = 48000
N = int(TOTAL * SR)
t = np.arange(N) / SR
rng = np.random.default_rng(44)
out = np.zeros((N, 2), np.float32)


def band(x, lo, hi, order=4):
    return signal.sosfilt(signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x)


def lowp(x, f, order=4):
    return signal.sosfilt(signal.butter(order, f, btype="low", fs=SR, output="sos"), x)


def place(sig, at, gain=1.0, pan=0.0):
    a, b = int(at * SR), min(N, int(at * SR) + len(sig))
    if b > a:
        out[a:b, 0] += sig[: b - a] * gain * np.cos((pan + 1) * np.pi / 4)
        out[a:b, 1] += sig[: b - a] * gain * np.sin((pan + 1) * np.pi / 4)


def shot_level(ids, high, low):
    pts = [(0, low)]
    for i in ids:
        a, b = SH[i]
        pts += [(a - 0.3, low), (a + 0.3, high), (b - 0.3, high), (b + 0.3, low)]
    pts += [(TOTAL, low)]
    pts.sort()
    xs, ys = zip(*pts)
    return np.interp(t, xs, ys).astype(np.float32)


swell = 0.55 + 0.45 * (0.6 * np.sin(2 * np.pi * t / 7.3) + 0.4 * np.sin(2 * np.pi * t / 11.1 + 1.3))
crest = np.clip(np.sin(2 * np.pi * t / 7.3 - 0.6), 0, 1) ** 3
ocean = (lowp(rng.standard_normal(N), 380) * 0.9 + 0.55 * band(rng.standard_normal(N), 1500, 7000) * (0.25 + crest)) * swell
lv = shot_level(["r01_ocean", "r05_stones_splash", "r08_squirrel_water", "r12_squirrel_continues", "r15_sunset"], 0.85, 0.28)
a, b = SH["r13_blessing_existing"]
lv *= np.clip(np.abs(t - (a + b) / 2) - (b - a) / 2 + 0.5, 0, 1)  # the AI clip brings its own sea sound
o = ocean * lv * 0.09
out[:, 0] += o
out[:, 1] += np.roll(o, 900)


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
    return (body * size).astype(np.float32)


def rustle(dur):
    k = np.arange(int(dur * SR)) / SR
    grains = (rng.random(len(k)) < 0.004).astype(float) * rng.uniform(0.3, 1, len(k))
    shape = np.minimum(1, k / 0.2) * np.minimum(1, (dur - k) / 0.3)
    return (band(grains + 0.08 * rng.standard_normal(len(k)), 2500, 11000) * shape).astype(np.float32)


def bell(dur=5.0, f=392.0):
    k = np.arange(int(dur * SR)) / SR
    s = sum(amp * np.sin(2 * np.pi * f * r * k) * np.exp(-k * d)
            for r, amp, d in [(0.5, 0.5, 0.6), (1, 1, 0.8), (1.19, 0.5, 1.1), (1.56, 0.35, 1.5), (2.0, 0.3, 1.9)])
    return (s * np.minimum(1, k / 0.004)).astype(np.float32)


for sid, rate, g in [("r03_army", 5.5, 0.05), ("r04_hanuman_lifts", 2.5, 0.04), ("r11_vanaras_laugh", 2.5, 0.03)]:
    a, b = SH[sid]
    x = a
    while x < b:
        place(thump(rng.uniform(55, 90)), x, g * rng.uniform(0.6, 1), rng.uniform(-0.5, 0.5))
        x += rng.exponential(1 / rate)
a, b = SH["r04_hanuman_lifts"]
place(stone_drop()[: int(0.9 * SR)], a + 1.2, 0.25)
a, b = SH["r05_stones_splash"]
for at in (a + 0.6, a + 1.9):
    place(stone_drop(), at, 0.35)
    place(splash(1.6, 1.4), at + 0.08, 0.15)
for sid in ("r08_squirrel_water", "r12_squirrel_continues"):
    a, b = SH[sid]
    x = a + 0.2
    while x < b - 0.3:
        place(splash(0.45, 0.5), x, 0.12, rng.uniform(-0.3, 0.3))
        x += rng.uniform(0.45, 0.9)
for sid, g in [("r09_squirrel_sand", 0.16), ("r10_squirrel_shakes", 0.14)]:
    a, b = SH[sid]
    place(rustle(b - a), a, g, 0.15)
place(bell(), SH["r15_sunset"][0] + 1.3, 0.09)  # just after "Jai Shri Ram"

out *= 0.5 / max(1e-6, np.abs(out).max())
out *= (np.minimum(1, t / 0.5) * np.minimum(1, (TOTAL - t) / 1.2))[:, None].astype(np.float32)
sf.write(sys.argv[1], out, SR)
print("wrote", sys.argv[1], round(N / SR, 2), "s")
