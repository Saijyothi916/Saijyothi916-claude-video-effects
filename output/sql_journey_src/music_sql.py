"""Original uplifting instrumental, 120 BPM, 30 bars = 60 s.
Form: intro 0-3 | verse 4-12 | build 13-14 | drop 15-26 (lands at 30 s) | outro 27-29."""
import numpy as np, sys, wave

SR = 44100
BPM = 120
BEAT = 60 / BPM
BAR = 4 * BEAT
NBARS = 30
N = int(NBARS * BAR * SR)
rng = np.random.default_rng(7)

import os
TR = int(os.environ.get("TRANSPOSE", "0"))
def mtof(m): return 440.0 * 2 ** ((m + TR - 69) / 12)

PROG = ["F", "G", "Am", "C"]
PAD = {"C": [60, 64, 67, 72], "F": [60, 65, 69, 72], "G": [59, 62, 67, 71], "Am": [60, 64, 69, 72]}
BASS = {"C": 36, "F": 41, "G": 43, "Am": 45}
def chord(bar):
    if bar == 13: return "F"
    if bar == 14: return "G"
    if bar >= 29: return "C"
    return PROG[bar % 4]

pad = np.zeros((2, N)); pluck = np.zeros(N); lead = np.zeros(N)
bass = np.zeros(N); drums = np.zeros(N); fx = np.zeros(N)
side = np.ones(N)  # sidechain gain

def place(buf, start_s, sig):
    i = int(start_s * SR)
    if i >= buf.shape[-1]: return
    j = min(buf.shape[-1], i + sig.shape[-1])
    buf[..., i:j] += sig[..., : j - i]

def saw_add(freq, dur, K):
    t = np.arange(int(dur * SR)) / SR
    out = np.zeros_like(t)
    for k in range(1, K + 1):
        if freq * k > 12000: break
        out += np.sin(2 * np.pi * freq * k * t + rng.uniform(0, 6.28)) / k
    return out

# ---------- pad ----------
for bar in range(NBARS):
    c = chord(bar)
    if bar <= 3: K, g = 4, 0.5 + 0.12 * bar
    elif bar <= 12: K, g = 7, 0.8
    elif bar <= 14: K, g = 7 + 4 * (bar - 12), 0.9
    elif bar <= 26: K, g = 14, 1.0
    else: K, g = 6, 0.8
    dur = BAR + 0.4
    t = np.arange(int(dur * SR)) / SR
    env = np.minimum(1, t / 0.25) * np.minimum(1, np.maximum(0, (dur - t) / 0.4))
    for ch, det in ((0, [-9, 0, 6]), (1, [-5, 3, 10])):
        s = np.zeros_like(t)
        for m in PAD[c]:
            for d in det:
                s += saw_add(mtof(m) * 2 ** (d / 1200), dur, K)
        place(pad[ch], bar * BAR, 0.042 * g * s * env)

# ---------- pluck arpeggio ----------
def pluck_note(freq, dur=0.9):
    t = np.arange(int(dur * SR)) / SR
    s = np.zeros_like(t)
    for k, a in enumerate([1, .5, .35, .2, .12, .08], 1):
        s += a * np.sin(2 * np.pi * freq * k * t) * np.exp(-t * (4 + 3 * k))
    return s * np.minimum(1, t / 0.003)

pattern = [0, 1, 2, 3, 2, 1, 2, 3]
for bar in range(NBARS):
    c = chord(bar); notes = [m + 12 for m in PAD[c]]
    if bar <= 3 or bar >= 27: step, vol = 2, 0.22   # quarter notes
    else: step, vol = 1, 0.2                        # eighths
    for e in range(0, 8, step):
        if bar == 29 and e > 0: break
        n = notes[pattern[e]]
        place(pluck, bar * BAR + e * BEAT / 2, vol * pluck_note(mtof(n), 1.6 if bar == 29 else 0.9))

# ---------- lead (drop) ----------
MOTIF = {"C": [(76, 1), (79, 1), (84, 1.5), (83, .5)],
         "F": [(81, 1), (84, 1), (81, 1), (79, 1)],
         "G": [(79, 1), (83, 1), (86, 1.5), (84, .5)],
         "Am": [(84, 1.5), (83, .5), (81, 1), (76, 1)]}
for bar in range(15, 27):
    pos = bar * BAR
    for m, b in MOTIF[chord(bar)]:
        dur = b * BEAT
        t = np.arange(int((dur + 0.15) * SR)) / SR
        f = mtof(m - 12) * (1 + 0.004 * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, t / 0.3))
        ph = 2 * np.pi * np.cumsum(f) / SR
        s = np.sin(ph) + .45 * np.sin(2 * ph) + .25 * np.sin(3 * ph) + .12 * np.sin(4 * ph)
        env = np.minimum(1, t / 0.02) * np.where(t < dur, 1, np.exp(-(t - dur) * 25)) * (0.75 + 0.25 * np.exp(-t * 3))
        place(lead, pos, 0.11 * s * env)
        pos += dur

# ---------- drums ----------
def kick():
    t = np.arange(int(0.4 * SR)) / SR
    f = 45 + 110 * np.exp(-t * 28)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7) + 0.3 * np.exp(-t * 300) * rng.standard_normal(len(t)) * 0.3
def hp_noise(n, w=4):
    x = rng.standard_normal(n)
    return x - np.convolve(x, np.ones(w) / w, "same")
def hat():
    t = np.arange(int(0.08 * SR)) / SR
    return hp_noise(len(t), 3) * np.exp(-t * 60)
def clap():
    t = np.arange(int(0.25 * SR)) / SR
    x = hp_noise(len(t), 8); x = np.convolve(x, np.ones(3) / 3, "same")
    env = sum(np.where(t >= o, np.exp(-(t - o) * (80 if o < .02 else 18)), 0) for o in (0, .01, .02))
    return x * env
def snare():
    t = np.arange(int(0.18 * SR)) / SR
    return (0.6 * hp_noise(len(t), 6) + 0.5 * np.sin(2 * np.pi * 190 * t)) * np.exp(-t * 22)

K_, H_, C_, S_ = kick(), hat(), clap(), snare()
def duck(at):
    i = int(at * SR); L = int(0.3 * SR)
    t = np.arange(L) / SR
    seg = 1 - 0.55 * np.exp(-t * 9)
    side[i:i + L] = np.minimum(side[i:i + L], seg[: len(side[i:i + L])])

for bar in range(NBARS):
    p = bar * BAR
    if 4 <= bar <= 12:
        for b in (0, 2): place(drums, p + b * BEAT, 0.5 * K_); duck(p + b * BEAT)
        for b in range(4): place(drums, p + b * BEAT + BEAT / 2, 0.12 * H_)
        if bar >= 8:
            for b in (1, 3): place(drums, p + b * BEAT, 0.18 * C_)
    if bar == 13:
        for b in range(4): place(drums, p + b * BEAT, 0.8 * K_); duck(p + b * BEAT)
        for e in range(8): place(drums, p + e * BEAT / 2, (0.15 + 0.02 * e) * S_)
    if bar == 14:
        for e in range(16): place(drums, p + e * BEAT / 4, (0.25 + 0.025 * e) * S_)
    if 15 <= bar <= 26:
        for b in range(4): place(drums, p + b * BEAT, 0.95 * K_); duck(p + b * BEAT)
        for b in (1, 3): place(drums, p + b * BEAT, 0.42 * C_)
        for e in range(8):
            place(drums, p + e * BEAT / 2, (0.16 if e % 2 else 0.07) * H_)
    if bar == 27:
        place(drums, p, 0.9 * K_)

# crash at drop and at outro
def crash(d=2.5):
    t = np.arange(int(d * SR)) / SR
    return hp_noise(len(t), 2) * np.exp(-t * 1.8)
place(fx, 15 * BAR, 0.18 * crash()); place(fx, 27 * BAR, 0.14 * crash())
# riser over bars 13-14
t = np.arange(int(2 * BAR * SR)) / SR
rise = (t / t[-1]) ** 2
f = 200 + 1800 * rise
place(fx, 13 * BAR, 0.10 * rise * hp_noise(len(t), 2) + 0.04 * rise * np.sin(2 * np.pi * np.cumsum(f) / SR))

# ---------- bass ----------
for bar in range(4, 29):
    c = chord(bar); fr = mtof(BASS[c])
    if bar <= 12 or bar >= 27:
        dur = BAR; starts = [0]
    elif bar <= 14:
        dur = BEAT / 2; starts = [e * BEAT / 2 for e in range(8)]
    else:
        dur = BEAT / 2; starts = [e * BEAT / 2 for e in range(8)]
    for s0 in starts:
        tt = np.arange(int(dur * SR)) / SR
        sig = np.sin(2 * np.pi * fr * tt) + 0.35 * np.sin(4 * np.pi * fr * tt) + 0.1 * np.sin(6 * np.pi * fr * tt)
        env = np.minimum(1, tt / 0.01) * np.minimum(1, (dur - tt) / 0.03)
        place(bass, bar * BAR + s0, (0.07 if bar <= 12 or bar >= 27 else 0.12) * sig * env)

# ---------- mix ----------
def reverb(x, seconds=2.2, seed=1):
    r = np.random.default_rng(seed)
    t = np.arange(int(seconds * SR)) / SR
    ir = r.standard_normal(len(t)) * np.exp(-t * 3.2)
    ir = np.convolve(ir, np.ones(6) / 6, "same"); ir /= np.sqrt(np.sum(ir ** 2))
    L = len(x) + len(ir)
    n = 1 << (L - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)[: len(x)]

mono_wet = pluck + 0.8 * lead
out = np.zeros((2, N))
for ch in (0, 1):
    out[ch] = pad[ch] * side + 0.6 * (pluck + lead) * (1 - 0.1 * ch) + 0.6 * (pluck * 0.9 + lead) * (0.9 + 0.1 * ch)
    out[ch] += 0.35 * reverb(mono_wet + 0.5 * pad[ch], seed=ch + 1)
    out[ch] += bass * side + drums + fx
# delay on lead (dotted eighth, ping-pong)
d = int(0.75 * BEAT * SR)
out[0, d:] += 0.25 * lead[:-d]; out[1, 2 * d:] += 0.18 * lead[:-2 * d]

# global fade in / out
t = np.arange(N) / SR
out *= np.minimum(1, t / 1.0) * np.minimum(1, np.maximum(0, (60 - t) / 2.5))
out = np.tanh(1.3 * out / np.max(np.abs(out)) * 1.2)
out /= np.max(np.abs(out)) / 0.89
pcm = (out.T * 32767).astype(np.int16)
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("wrote", sys.argv[1], N / SR, "s")
