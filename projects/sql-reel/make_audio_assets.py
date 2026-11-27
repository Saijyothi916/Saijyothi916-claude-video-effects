#!/usr/bin/env python3
"""Synthesise the reel's sound effects and soft background music (royalty-free, made from scratch).

usage: python make_audio_assets.py [duration_seconds]
writes assets/audio/*.wav (48 kHz)
"""
import os, sys, wave
import numpy as np

SR = 48000
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'audio')
rng = np.random.default_rng(7)


def save(name, x, stereo=False):
    x = np.asarray(x, np.float64)
    peak = np.abs(x).max() or 1.0
    x = x / peak * 0.89  # normalise to about -1 dBFS; the mix sets the real level
    if not stereo:
        x = np.stack([x, x], 1)
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(OUT, name), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())


def t_axis(d):
    return np.arange(int(d * SR)) / SR


def biquad_bp(x, f, q=1.2):
    """Band-pass with a per-sample centre frequency (array f)."""
    y = np.zeros_like(x); x1 = x2 = y1 = y2 = 0.0
    for i in range(len(x)):
        w0 = 2 * np.pi * f[i] / SR; al = np.sin(w0) / (2 * q); c = np.cos(w0); a0 = 1 + al
        b0, b2, a1, a2 = al / a0, -al / a0, -2 * c / a0, (1 - al) / a0
        yi = b0 * x[i] + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, x[i], y1, yi
        y[i] = yi
    return y


def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.zeros_like(x); s = 0.0
    for i in range(len(x)):
        s = (1 - a) * x[i] + a * s; y[i] = s
    return y


def whoosh(d=0.55, f0=250, f1=3200):
    t = t_axis(d); n = rng.standard_normal(len(t))
    f = f0 * (f1 / f0) ** (np.sin(np.pi * t / d * 0.5) ** 2)
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.6
    return biquad_bp(n, f, 1.4) * env


def pop(d=0.18):
    t = t_axis(d)
    f = 260 + 520 * np.exp(-t / 0.018)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * np.exp(-t / 0.045) + 0.25 * np.sin(2 * ph) * np.exp(-t / 0.02)
    x[: int(0.002 * SR)] *= np.linspace(0, 1, int(0.002 * SR))
    return x


def bell(freq, d, decay):
    t = t_axis(d)
    x = (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 2.01 * t) * np.exp(-t / (decay * 0.4))
         + 0.12 * np.sin(2 * np.pi * freq * 3.02 * t) * np.exp(-t / (decay * 0.25)))
    a = np.minimum(1, t / 0.004)
    return x * a * np.exp(-t / decay)


def place(buf, x, at):
    i = int(at * SR); buf[i:i + len(x)] += x[: max(0, len(buf) - i)]


def note(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def music(dur):
    """Soft lo-fi style bed: warm pad chords + gentle plucked arpeggio, no drums."""
    bpm = 84; beat = 60 / bpm; bar = 4 * beat
    prog = [[48, 55, 59, 64], [45, 52, 55, 60], [41, 48, 52, 57], [43, 50, 55, 59]]  # Cmaj7 Am7 Fmaj7 G
    L = np.zeros(int((dur + 2 * bar + 2) * SR)); R = np.zeros_like(L)
    nbar = int(dur / bar) + 2
    for b in range(nbar):
        ch = prog[b % 4]; t0 = b * bar
        # pad
        t = t_axis(bar + 1.0)
        env = np.minimum(1, t / 0.9) * np.minimum(1, np.maximum(0, (bar + 1.0 - t) / 1.0))
        for k, m in enumerate(ch):
            f = note(m + 12)
            for det, pan in ((-0.12, 0.3), (0.12, 0.7)):
                ff = f * 2 ** (det / 12 / 8)
                s = (np.sin(2 * np.pi * ff * t) + 0.18 * np.sin(4 * np.pi * ff * t)) * env * 0.11
                i = int(t0 * SR); n = min(len(s), len(L) - i)
                L[i:i + n] += s[:n] * (1 - pan); R[i:i + n] += s[:n] * pan
        # bass
        tb = t_axis(bar)
        sb = np.sin(2 * np.pi * note(ch[0] - 12) * tb) * np.exp(-tb / 1.6) * np.minimum(1, tb / 0.02) * 0.32
        i = int(t0 * SR); n = min(len(sb), len(L) - i); L[i:i + n] += sb[:n]; R[i:i + n] += sb[:n]
        # pluck arpeggio, eighth notes
        arp = [ch[1] + 12, ch[2] + 12, ch[3] + 12, ch[2] + 12, ch[1] + 24, ch[3] + 12, ch[2] + 12, ch[3] + 12]
        for k, m in enumerate(arp):
            tp = t_axis(0.9)
            f = note(m)
            s = (np.sin(2 * np.pi * f * tp) + 0.3 * np.sin(4 * np.pi * f * tp) * np.exp(-tp / 0.08)) \
                * np.exp(-tp / 0.28) * np.minimum(1, tp / 0.003) * (0.15 if k % 2 == 0 else 0.10)
            i = int((t0 + k * beat / 2 + (0.02 if k % 2 else 0)) * SR); n = min(len(s), len(L) - i)
            pan = 0.35 + 0.3 * (k % 3) / 2
            L[i:i + n] += s[:n] * (1 - pan); R[i:i + n] += s[:n] * pan
    L = lowpass(L, 4200); R = lowpass(R, 4200)
    # tape-ish soft saturation
    L = np.tanh(L * 1.4); R = np.tanh(R * 1.4)
    n = int(dur * SR); x = np.stack([L[:n], R[:n]], 1)
    fade_in = int(0.8 * SR); fade_out = int(1.6 * SR)
    x[:fade_in] *= np.linspace(0, 1, fade_in)[:, None]
    x[-fade_out:] *= np.linspace(1, 0, fade_out)[:, None] ** 1.5
    return x


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    dur = float(sys.argv[1]) if len(sys.argv) > 1 else 45.0
    save('sfx_whoosh.wav', whoosh())
    save('sfx_whoosh_soft.wav', lowpass(whoosh(0.45, 200, 1800), 3000))
    save('sfx_pop.wav', pop())
    save('sfx_ding.wav', bell(note(88), 0.9, 0.28))
    b = np.zeros(int(1.2 * SR))
    for k, m in enumerate([84, 88, 91]):
        place(b, bell(note(m), 0.9, 0.22), k * 0.07)
    save('sfx_reveal.wav', b)
    c = np.zeros(int(2.6 * SR))
    for k, m in enumerate([72, 76, 79, 84]):
        place(c, bell(note(m), 2.2, 0.75), k * 0.09)
    save('sfx_closing.wav', c)
    save('music_bed.wav', music(dur), stereo=True)
    print('audio assets written to', OUT)
