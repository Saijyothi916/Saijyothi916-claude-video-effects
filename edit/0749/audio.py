#!/usr/bin/env python3
"""Voice cleanup + synthesized music bed + context sound effects for reel 0749.
All sounds are generated here (no third-party samples), so there is no licensing issue.
Output: build/voice.wav, build/music.wav, build/sfx.wav, build/mix.wav (48 kHz stereo, pre-master)."""
import json, os, subprocess, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(HERE, 'build'); os.makedirs(B, exist_ok=True)
SR = 48000
T0, T1 = 0.0, 45.1          # source range used by the video
DUR = T1 - T0
rng = np.random.default_rng(7)


def run(cmd): subprocess.run(cmd, check=True)


def write(path, x):
    x = np.clip(x, -1, 1)
    if x.ndim == 1: x = np.stack([x, x], 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def read(path):
    with wave.open(path) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        return a.reshape(-1, w.getnchannels())


def db(v): return 10 ** (v / 20)
def tt(d): return np.arange(int(d * SR)) / SR
def env_exp(d, k): return np.exp(-tt(d) * k)


def lp(x, fc):  # one-pole low-pass
    a = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); s = 0.0
    for i in range(len(x)): s = (1 - a) * x[i] + a * s; y[i] = s
    return y


def lp_fast(x, fc):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, fc, 'low', fs=SR, output='sos'), x)


def hp_fast(x, fc):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, fc, 'high', fs=SR, output='sos'), x)


def bp_fast(x, lo, hi):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)


# ---------------- 1. voice ----------------
def voice():
    src = os.path.join(HERE, 'source.mp4'); out = os.path.join(B, 'voice.wav')
    chain = ','.join([
        'highpass=f=90',
        'afftdn=nr=8:nf=-52:tn=1',                  # gentle: removes fan hiss without dulling the voice
        'equalizer=f=220:t=q:w=1.2:g=-3',           # less boom / muddiness (the phone mic is dull)
        'equalizer=f=450:t=q:w=1.4:g=-2',           # less "boxy / blocked" sound
        'equalizer=f=2500:t=q:w=1.2:g=3',           # intelligibility
        'equalizer=f=4500:t=q:w=1.4:g=5',           # clarity / presence
        'highshelf=f=8000:g=4',                     # air
        'deesser=i=0.3',                            # keep the brighter 's' sounds smooth
        'acompressor=threshold=-26dB:ratio=2.5:attack=10:release=150:makeup=5',
        'alimiter=limit=0.89',
    ])
    run(['ffmpeg', '-v', 'error', '-y', '-ss', str(T0), '-t', str(DUR), '-i', src, '-vn', '-af', chain,
         '-ar', str(SR), '-ac', '2', out])
    return read(out)


# ---------------- 2. music (generated) ----------------
def note(n): return 440 * 2 ** ((n - 69) / 12)


def music():
    bpm = 100; beat = 60 / bpm; bar = 4 * beat
    n = int(DUR * SR); L = np.zeros(n); R = np.zeros(n)
    prog = [(57, [57, 60, 64, 67]), (53, [53, 57, 60, 64]), (48, [48, 52, 55, 60]), (55, [55, 59, 62, 67])]  # Am7 Fmaj7 C G
    def add(sig, t, pan=0.0, g=1.0):
        i = int(t * SR); j = min(n, i + len(sig))
        if i >= n or j <= i: return
        s = sig[:j - i] * g
        L[i:j] += s * (1 - max(0, pan)); R[i:j] += s * (1 + min(0, pan))
    nbars = int(DUR / bar) + 2
    for b in range(nbars):
        t0 = b * bar; root, ch = prog[b % 4]
        # warm pad
        d = bar + 0.3; x = tt(d)
        pad = sum(np.sin(2 * np.pi * note(m) * x * (1 + dt)) for m in ch for dt in (-0.0015, 0.0015)) / 8
        pad += 0.25 * sum(np.sin(4 * np.pi * note(m) * x) for m in ch) / 4
        a = np.minimum(1, x / 0.35) * np.minimum(1, (d - x) / 0.35)
        add(lp_fast(pad * a, 1800), t0, 0, 0.22)
        # plucky arpeggio on eighths (rhodes-ish)
        pat = [0, 2, 1, 3, 2, 1, 3, 2]
        for k in range(8):
            m = ch[pat[k]] + 12; dd = 0.6; x = tt(dd)
            s = (np.sin(2 * np.pi * note(m) * x) + 0.35 * np.sin(4 * np.pi * note(m) * x) * np.exp(-x * 9)) * np.exp(-x * 6)
            add(s * np.minimum(1, x / 0.004), t0 + k * beat / 2, 0.35 if k % 2 else -0.35, 0.10)
        # bass
        for k in (0, 2.5):
            dd = beat * 1.4; x = tt(dd); f = note(root - 12)
            s = np.tanh(1.6 * np.sin(2 * np.pi * f * x)) * np.minimum(1, x / 0.01) * np.exp(-x * 1.6)
            add(lp_fast(s, 500), t0 + k * beat, 0, 0.30)
        # drums
        for k in range(4):
            tb = t0 + k * beat
            if k in (0, 2):
                x = tt(0.35); f = 45 + 90 * np.exp(-x * 30)
                add(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 9), tb, 0, 0.55)
            if k in (1, 3):
                x = tt(0.2); s = bp_fast(rng.standard_normal(len(x)), 900, 5000) * np.exp(-x * 22)
                add(s, tb, 0, 0.10)
            x = tt(0.06); h = hp_fast(rng.standard_normal(len(x)), 7000) * np.exp(-x * 70)
            add(h, tb + beat / 2, 0.2, 0.06)
    mus = np.stack([L, R], 1)
    tl = np.arange(n) / SR
    # arrangement: lighter during the hook, full from "So," (3.67), dramatic drop-out before the final point
    g = np.ones(n)
    g *= np.where(tl < 3.6, 0.55, 1.0)
    drop = (tl >= 37.95) & (tl < 39.0); g[drop] = 0.0
    g = np.convolve(g, np.ones(int(0.05 * SR)) / int(0.05 * SR), 'same')
    g *= np.minimum(1, tl / 0.4) * np.clip((DUR - tl) / 1.2, 0, 1)
    return mus * g[:, None]


# ---------------- 3. sound effects (generated) ----------------
def sfx_bank():
    S = {}
    x = tt(0.12); f = 900 * np.exp(-x * 25) + 300
    S['pop'] = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 40) * np.minimum(1, x / 0.002)
    x = tt(0.55); nz = rng.standard_normal(len(x)); sweep = np.sin(np.pi * x / 0.55) ** 2
    S['whoosh'] = bp_fast(nz, 400, 4000) * sweep * 0.6
    x = tt(1.4)
    S['ding'] = sum(a * np.sin(2 * np.pi * f * x) * np.exp(-x * k) for f, a, k in [(1318, 1, 3), (2637, 0.35, 5), (3951, 0.15, 8), (1976, 0.2, 4)]) * 0.7
    x = tt(0.9)
    bell = sum(a * np.sin(2 * np.pi * f * x) * np.exp(-x * k) for f, a, k in [(2093, 1, 5), (4186, 0.4, 8), (2637, 0.5, 6)])
    clk = np.zeros(len(x)); c = hp_fast(rng.standard_normal(int(0.03 * SR)), 2000) * np.exp(-tt(0.03) * 120)
    for o in (0.0, 0.05): clk[int(o * SR):int(o * SR) + len(c)] += c
    coins = np.zeros(len(x))
    for o in np.arange(0.12, 0.6, 0.045):
        cf = rng.uniform(4500, 7000); cc = np.sin(2 * np.pi * cf * tt(0.08)) * np.exp(-tt(0.08) * 50)
        coins[int(o * SR):int(o * SR) + len(cc)] += cc * rng.uniform(0.2, 0.45)
    S['cash'] = (0.8 * clk + 0.6 * np.concatenate([np.zeros(int(0.08 * SR)), bell])[:len(x)] + coins) * 0.6
    # record scratch: noise through a fast pitch-swept band
    x = tt(0.45); s = np.zeros(len(x))
    for seg, (a, b) in enumerate([(0, 0.18), (0.18, 0.45)]):
        i, j = int(a * SR), int(b * SR); xx = tt(b - a)
        f = (300 + 2200 * (xx / (b - a))) if seg == 0 else (2500 - 2300 * (xx / (b - a)))
        car = np.sin(2 * np.pi * np.cumsum(f) / SR) * rng.standard_normal(len(xx)) * 0.6 + 0.4 * np.sin(2 * np.pi * np.cumsum(f) / SR)
        s[i:j] = car[:j - i] * np.sin(np.pi * xx / (b - a))
    S['scratch'] = bp_fast(s, 250, 6000) * 0.8
    # cartoon "wah-wah" fail: two falling muted brass notes
    out = []
    for f0, d in [(392, 0.28), (370, 0.28), (349, 0.55)]:
        x = tt(d); f = f0 * (1 - 0.06 * x / d) * (1 + 0.012 * np.sin(2 * np.pi * 6 * x))
        ph = 2 * np.pi * np.cumsum(f) / SR
        w = sum(np.sin(k * ph) / k for k in range(1, 8)); a = np.minimum(1, x / 0.03) * np.minimum(1, (d - x) / 0.06)
        out.append(lp_fast(w * a, 1400) * 0.5)
    S['fail'] = np.concatenate(out)
    x = tt(0.06); S['click'] = hp_fast(rng.standard_normal(len(x)), 1500) * np.exp(-x * 140) * 0.8
    x = tt(0.18); S['tick'] = (np.sin(2 * np.pi * 1760 * x) + 0.5 * np.sin(2 * np.pi * 2640 * x)) * np.exp(-x * 30) * 0.6
    x = tt(0.9)
    n1 = np.sin(2 * np.pi * 1047 * x) * np.exp(-x * 7); n2 = np.sin(2 * np.pi * 1568 * x) * np.exp(-x * 6)
    S['notif'] = (n1 + np.concatenate([np.zeros(int(0.11 * SR)), n2])[:len(x)]) * 0.5
    x = tt(1.6); f = 38 + 50 * np.exp(-x * 6)
    S['boom'] = (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 2.2) + lp_fast(rng.standard_normal(len(x)), 200) * np.exp(-x * 5) * 0.4) * 0.9
    x = tt(0.45); S['buzz'] = lp_fast(np.sign(np.sin(2 * np.pi * 150 * x)) * 0.5 + np.sign(np.sin(2 * np.pi * 157 * x)) * 0.5, 1800) * np.minimum(1, (0.45 - x) / 0.05) * 0.35
    x = tt(0.5); f = 300 + 900 * (x / 0.5) ** 2
    S['rise'] = bp_fast(rng.standard_normal(len(x)), 500, 5000) * (x / 0.5) ** 2 * 0.5 + np.sin(2 * np.pi * np.cumsum(f) / SR) * (x / 0.5) * 0.15
    return S


# (source time, sound, gain dB) — each one sits on a spoken word or an on-screen event
CUES = [
    (0.10, 'pop', -16), (1.56, 'cash', -12), (3.62, 'whoosh', -15),
    (5.03, 'pop', -17), (6.65, 'fail', -17), (9.13, 'scratch', -15),
    (9.75, 'whoosh', -15), (12.73, 'click', -12), (14.57, 'ding', -17),
    (15.90, 'pop', -17), (18.66, 'pop', -18), (20.00, 'rise', -18), (20.82, 'ding', -20),
    (22.00, 'pop', -17), (23.30, 'pop', -17), (24.71, 'notif', -15),
    (27.25, 'whoosh', -16), (28.00, 'tick', -14), (30.47, 'tick', -14), (31.77, 'tick', -14),
    (33.40, 'whoosh', -17), (36.15, 'cash', -15), (38.02, 'boom', -10),
    (40.28, 'buzz', -18), (40.64, 'ding', -15), (42.95, 'whoosh', -15), (43.70, 'click', -10), (43.75, 'pop', -14),
]


def sfx():
    S = sfx_bank(); n = int(DUR * SR); out = np.zeros(n)
    for t, k, g in CUES:
        i = int((t - T0) * SR); s = S[k] / (np.abs(S[k]).max() + 1e-9) * db(g + 3)
        j = min(n, i + len(s)); out[i:j] += s[:j - i]
    return np.stack([out, out], 1)


def main():
    v = voice(); n = int(DUR * SR); v = np.pad(v, ((0, max(0, n - len(v))), (0, 0)))[:n]
    m = music(); s = sfx()
    # sidechain-style ducking of the music under the voice
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    e = np.abs(v.mean(1)); e = maximum_filter1d(e, int(0.12 * SR)); e = uniform_filter1d(e, int(0.15 * SR))
    speaking = np.clip((20 * np.log10(e + 1e-6) + 45) / 12, 0, 1)
    duck = 1 - 0.55 * speaking
    mus_gain = db(-21)
    mix = v + m * mus_gain * duck[:, None] + s
    write(os.path.join(B, 'music.wav'), m * mus_gain); write(os.path.join(B, 'sfx.wav'), s)
    write(os.path.join(B, 'mix.wav'), mix * 0.8)
    print('wrote', os.path.join(B, 'mix.wav'))


if __name__ == '__main__':
    main()
