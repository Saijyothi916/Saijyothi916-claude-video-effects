"""Soft synthesized score for the 100 followers reel: warm pad, music-box
arpeggio, a fabric whoosh as the ribbon unties, a bell chime as it opens
(~2.2 s) and a gentle sparkle when the title lands (~3.05 s)."""
import wave

import numpy as np

SR = 48000

def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)

def env(n, a, r):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na) ** 2
    e[-nr:] *= np.linspace(1, 0, nr) ** 2
    return e

def bell(f, dur, amp, partials=((1, 1.0, 1.0), (2.76, 0.45, 1.8), (5.40, 0.25, 2.6), (8.93, 0.12, 3.5))):
    t = np.arange(int(dur * SR)) / SR
    out = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * 2.2 * d) for m, a, d in partials)
    return amp * out * np.minimum(t / 0.003, 1)

def musicbox(f, dur, amp):
    t = np.arange(int(dur * SR)) / SR
    s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 6)
    return amp * s * np.exp(-t * 3.2) * np.minimum(t / 0.004, 1)

def put(buf, sig, at, pan=0.0):
    i = int(at * SR)
    sig = sig[: max(0, len(buf) - i)]
    buf[i:i + len(sig), 0] += sig * (1 - pan) * 0.5 ** 0.5 * (1 + 0)
    buf[i:i + len(sig), 1] += sig * (1 + pan) * 0.5 ** 0.5

def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):  # small one-pole; fine for 8 s
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y

def make_audio(path, dur=8.0):
    n = int(dur * SR)
    buf = np.zeros((n, 2))
    t = np.arange(n) / SR
    rng = np.random.default_rng(7)

    # warm pad: Cmaj9 -> Am7 -> Fmaj7 -> Gsus/C (2 s each)
    chords = [[48, 55, 64, 71, 74], [45, 52, 60, 67, 72], [41, 53, 57, 64, 69], [43, 55, 62, 65, 72]]
    pad = np.zeros(n)
    for k, ch in enumerate(chords):
        a, b = int(k * 2 * SR), int(min((k + 1) * 2 * SR + 0.6 * SR, n))
        seg_t = t[a:b] - t[a]
        e = env(b - a, 0.6, 0.7)
        for m in ch:
            f = hz(m)
            for det in (-0.12, 0.12):
                ff = f * 2 ** (det / 12)
                pad[a:b] += e * (np.sin(2 * np.pi * ff * seg_t) + 0.18 * np.sin(2 * np.pi * 2 * ff * seg_t)) / len(ch)
    pad *= 0.16 * (1 + 0.08 * np.sin(2 * np.pi * 0.25 * t))
    buf[:, 0] += pad
    buf[:, 1] += np.roll(pad, int(0.012 * SR))

    # music-box arpeggio (gentle, 0.25 s steps), enters softly
    step = 0.25
    for k, ch in enumerate(chords):
        notes = [ch[2] + 12, ch[3] + 12, ch[4] + 12, ch[3] + 12, ch[2] + 24, ch[3] + 12, ch[4] + 12, ch[1] + 24]
        for j, m in enumerate(notes):
            at = k * 2 + j * step
            if at > dur - 0.6:
                break
            amp = 0.055 * min(1, 0.4 + at / 3)
            put(buf, musicbox(hz(m), 1.4, amp), at, pan=0.35 * np.sin(j * 1.7))

    # ribbon whoosh: band-limited noise swelling 1.25 -> 2.6 s
    w0, w1 = int(1.15 * SR), int(2.7 * SR)
    noise = rng.standard_normal(w1 - w0)
    nb = lowpass(noise, 1800) - lowpass(noise, 300)
    x = np.linspace(0, 1, w1 - w0)
    whoosh = nb * np.sin(np.pi * x) ** 2 * 0.22
    buf[w0:w1, 0] += whoosh
    buf[w0:w1, 1] += np.roll(whoosh, 300)

    # sparkle run leading into the chime
    run = [84, 88, 91, 95, 96, 100]
    for j, m in enumerate(run):
        put(buf, bell(hz(m), 1.2, 0.05), 1.75 + j * 0.07, pan=-0.6 + j * 0.24)
    # main chime as the ribbon opens
    for m, a in [(72, 0.20), (79, 0.13), (84, 0.11), (88, 0.07)]:
        put(buf, bell(hz(m), 3.5, a), 2.2, pan=0.1)
    # gentle sparkle when the title lands
    for j, m in enumerate([96, 100, 103, 108]):
        put(buf, bell(hz(m), 1.2, 0.035), 3.05 + j * 0.05, pan=0.5 - j * 0.3)
    # soft resolve chime for the thank-you message
    for m, a in [(76, 0.09), (84, 0.07)]:
        put(buf, bell(hz(m), 2.5, a), 5.5, pan=-0.1)

    # simple room reverb (feedback delays)
    rev = np.zeros_like(buf)
    for d, g in [(0.031, 0.35), (0.047, 0.30), (0.071, 0.25), (0.113, 0.2), (0.167, 0.15)]:
        k = int(d * SR)
        rev[k:] += buf[:-k] * g
    buf = buf + 0.6 * rev[:, ::-1]

    fade = np.ones(n)
    fade[: int(0.4 * SR)] = np.linspace(0, 1, int(0.4 * SR))
    fade[-int(1.2 * SR):] = np.linspace(1, 0, int(1.2 * SR)) ** 1.5
    buf *= fade[:, None]
    buf /= np.max(np.abs(buf)) + 1e-9
    buf *= 0.6  # ~ -4.4 dBFS peak, soft overall
    pcm = (buf * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

if __name__ == "__main__":
    import sys
    make_audio(sys.argv[1])
