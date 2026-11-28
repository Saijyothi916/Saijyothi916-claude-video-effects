#!/usr/bin/env python3
"""Original background music + sound effects for the reel, synthesised (no stock / licensed audio).

usage: python audio.py timeline.json duration out_music.wav out_sfx.wav
"""
import json, sys, wave
import numpy as np

SR = 44100
rng = np.random.default_rng(11)


def write(path, x):
    x = np.clip(x, -1, 1); x = (x * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(x.tobytes())


def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.zeros_like(x); s = 0.0
    for i in range(len(x)): s = (1 - a) * x[i] + a * s; y[i] = s
    return y


def lp_fast(x, fc, n=2):
    from scipy.signal import butter, lfilter  # noqa
    b, a = butter(n, fc / (SR / 2)); return lfilter(b, a, x)


def note(f): return 440.0 * 2 ** ((f - 69) / 12)


def music(dur):
    bpm = 88; beat = 60 / bpm; n = int(dur * SR) + SR
    L = np.zeros(n); R = np.zeros(n)
    prog = [[48, 55, 59, 64], [45, 52, 55, 60], [41, 48, 52, 57], [43, 50, 55, 59]]  # Cmaj7 Am7 Fmaj7 G
    bar = 4 * beat; t_all = np.arange(n) / SR
    for bi in range(int(dur / bar) + 2):
        ch = prog[bi % 4]; t0 = bi * bar; i0 = int(t0 * SR); i1 = min(n, int((t0 + bar) * SR) + SR // 4)
        if i0 >= n: break
        t = np.arange(i1 - i0) / SR
        env = np.minimum(1, t / 0.6) * np.exp(-t * 0.25)
        pad = sum(np.sin(2 * np.pi * note(m) * t * (1 + d)) for m in ch for d in (-0.002, 0.002)) / 8
        pad += 0.25 * sum(np.sin(2 * np.pi * note(m + 12) * t) for m in ch[1:]) / 3
        L[i0:i1] += 0.20 * pad * env; R[i0:i1] += 0.20 * pad * env * 0.95
        # soft bass
        bs = np.sin(2 * np.pi * note(ch[0] - 12) * t) * np.exp(-t * 1.2) * np.minimum(1, t / 0.02)
        L[i0:i1] += 0.22 * bs; R[i0:i1] += 0.22 * bs
        # plucked arpeggio (8ths)
        arp = [ch[1] + 12, ch[2] + 12, ch[3] + 12, ch[2] + 12]
        for k in range(8):
            j0 = i0 + int(k * beat / 2 * SR); m = arp[k % 4]
            if j0 >= n: break
            tt = np.arange(min(int(0.6 * SR), n - j0)) / SR
            pl = (np.sin(2 * np.pi * note(m) * tt) + 0.3 * np.sin(4 * np.pi * note(m) * tt)) * np.exp(-tt * 7) * np.minimum(1, tt / 0.004)
            pan = 0.5 + 0.3 * np.sin(k)
            L[j0:j0 + len(tt)] += 0.10 * pl * (1 - pan) * 2; R[j0:j0 + len(tt)] += 0.10 * pl * pan * 2
    # gentle drums: kick on 1 & 3, shaker on 8ths
    for k in range(int(dur / beat) + 1):
        j0 = int(k * beat * SR)
        if j0 >= n: break
        if k % 2 == 0:
            tt = np.arange(min(int(0.35 * SR), n - j0)) / SR
            kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 9)
            L[j0:j0 + len(tt)] += 0.28 * kick; R[j0:j0 + len(tt)] += 0.28 * kick
        if k % 4 in (1, 3):  # soft snap
            tt = np.arange(min(int(0.2 * SR), n - j0)) / SR
            sn = rng.normal(0, 1, len(tt)) * np.exp(-tt * 22)
            L[j0:j0 + len(tt)] += 0.05 * sn; R[j0:j0 + len(tt)] += 0.05 * sn
        for h in (0, 0.5):
            jh = j0 + int(h * beat * SR); tt = np.arange(min(int(0.06 * SR), max(0, n - jh))) / SR
            if len(tt) == 0: continue
            hat = np.diff(rng.normal(0, 1, len(tt) + 1)) * np.exp(-tt * 60)
            L[jh:jh + len(tt)] += 0.025 * hat; R[jh:jh + len(tt)] += 0.03 * hat
    x = np.stack([L, R], 1)[:int(dur * SR)]
    x /= np.abs(x).max() + 1e-9
    fade = np.ones(len(x)); fi, fo = int(1.0 * SR), int(2.0 * SR)
    fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo)
    return x * fade[:, None] * 0.8


def sfx_pop(f=900):
    t = np.arange(int(0.12 * SR)) / SR
    return np.sin(2 * np.pi * f * t * (1 + 0.8 * np.exp(-t * 40))) * np.exp(-t * 35)


def sfx_whoosh(d=0.45, up=True):
    m = int(d * SR); t = np.arange(m) / SR; x = rng.normal(0, 1, m)
    env = np.sin(np.pi * t / d) ** 2
    # sweeping band: cheap two-pole resonator with moving centre
    fc = (300 + 3000 * (t / d)) if up else (3300 - 3000 * (t / d))
    y = np.zeros(m); y1 = y2 = 0.0; r = 0.97
    for i in range(m):
        w = 2 * np.pi * fc[i] / SR; v = x[i] + 2 * r * np.cos(w) * y1 - r * r * y2; y2, y1 = y1, v; y[i] = v
    y /= np.abs(y).max() + 1e-9
    return y * env


def sfx_tick():
    t = np.arange(int(0.03 * SR)) / SR
    return rng.normal(0, 1, len(t)) * np.exp(-t * 300) * 0.6 + np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 200) * 0.3


def sfx_ding():
    t = np.arange(int(0.9 * SR)) / SR
    return (np.sin(2 * np.pi * 1318.5 * t) + 0.6 * np.sin(2 * np.pi * 1975.5 * t) * (t > 0.09)) * np.exp(-t * 5) * 0.6


def sfx_stamp():
    t = np.arange(int(0.3 * SR)) / SR
    return (np.sin(2 * np.pi * (60 + 120 * np.exp(-t * 25)) * t) * np.exp(-t * 14) + rng.normal(0, 1, len(t)) * np.exp(-t * 40) * 0.4)


def sfx_paper():
    t = np.arange(int(0.18 * SR)) / SR; x = rng.normal(0, 1, len(t)) * np.exp(-t * 25)
    return np.diff(np.concatenate([[0], x])) * 0.6


def build_sfx(tl, dur):
    n = int(dur * SR) + SR; out = np.zeros(n)
    def add(at, s, g):
        i = int(at * SR)
        if i < 0 or i >= n: return
        m = min(len(s), n - i); out[i:i + m] += g * s[:m]
    for cue in tl.get('sfx', []):
        k, at, g = cue['type'], cue['at'], cue.get('gain', 0.3)
        s = {'pop': lambda: sfx_pop(cue.get('f', 900)), 'whoosh': lambda: sfx_whoosh(cue.get('d', 0.45), cue.get('up', True)),
             'tick': sfx_tick, 'ding': sfx_ding, 'stamp': sfx_stamp, 'paper': sfx_paper}[k]()
        add(at, s, g)
    out = out[:int(dur * SR)]
    return np.stack([out, out], 1)


if __name__ == '__main__':
    tl = json.load(open(sys.argv[1])); dur = float(sys.argv[2])
    write(sys.argv[3], music(dur)); write(sys.argv[4], build_sfx(tl, dur)); print('audio ok')
