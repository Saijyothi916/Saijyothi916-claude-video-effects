"""Soft, emotional piano score for the Jyo Analytics 100-followers reel (all
synthesized): felt piano chords, a simple melody, a satin swish as the ribbon
is pulled, a chime when it opens, a gentle swell on the push-in, sparkles when
the title lands and a warm closing chord."""
import wave

import numpy as np

from audio_100_followers import SR, hz, bell, musicbox, put, lowpass


def piano(f, dur, amp, soft=1.0):
    t = np.arange(int(dur * SR)) / SR
    out = np.zeros_like(t)
    for k, (a, d) in enumerate([(1.0, 0.9), (0.45, 1.6), (0.22, 2.4), (0.12, 3.2), (0.06, 4.0)], start=1):
        fk = f * k * (1 + 0.0004 * k * k)
        out += a * np.sin(2 * np.pi * fk * t) * np.exp(-t * d * (0.8 + 0.4 * soft))
    out += 0.3 * np.sin(2 * np.pi * f * 1.002 * t) * np.exp(-t * 0.7)
    att = np.minimum(t / 0.012, 1)
    rel = np.ones_like(t)
    nr = int(0.3 * SR)
    rel[-nr:] = np.linspace(1, 0, nr)
    return amp * out * att * rel


def make_audio(path, dur, chime, untie, move, burst, final):
    n = int(dur * SR)
    buf = np.zeros((n, 2))
    rng = np.random.default_rng(5)
    bar = 2.4
    # Cmaj9 | G/B | Am7 | Fmaj7  (x2, then a resolving C)
    prog = [[36, 48, 55, 62, 64], [35, 47, 55, 62, 67], [33, 45, 55, 60, 64], [29, 41, 57, 60, 64]]
    nbars = int(dur / bar) + 1
    for b in range(nbars):
        ch = prog[b % 4] if b < nbars - 1 else [36, 48, 55, 64, 67]
        at = b * bar
        put(buf, piano(hz(ch[0]), bar + 1.5, 0.10), at, pan=-0.1)
        put(buf, piano(hz(ch[1]), bar + 1.5, 0.07), at + 0.02, pan=-0.2)
        for j, m in enumerate(ch[2:]):
            put(buf, piano(hz(m), bar + 1.2, 0.045), at + 0.35 + j * 0.18, pan=0.1 + 0.12 * j)
            put(buf, piano(hz(m), bar * 0.5 + 0.8, 0.03), at + bar * 0.5 + 0.35 + j * 0.18, pan=0.2)
    # simple melody (enters with the reveal)
    mel = [(76, 0), (74, 0.6), (72, 1.2), (79, 2.4), (76, 3.0), (74, 3.6), (72, 4.8), (71, 5.4), (72, 6.0),
           (76, 7.2), (79, 7.8), (84, 8.4)]
    for m, off in mel:
        at = chime + 0.2 + off * 0.95
        if at < dur - 1.2:
            put(buf, piano(hz(m), 2.2, 0.06, soft=0.6), at, pan=0.15)

    # satin swish (ribbon pulled apart)
    w0, w1 = int((untie[0] - 0.1) * SR), int((untie[1] + 0.2) * SR)
    noise = rng.standard_normal(w1 - w0)
    nb = lowpass(noise, 5000) - lowpass(noise, 900)
    x = np.linspace(0, 1, w1 - w0)
    sw = nb * (np.sin(np.pi * x) ** 2) * (0.7 + 0.3 * np.sin(x * 40)) * 0.10
    buf[w0:w1, 0] += sw
    buf[w0:w1, 1] += np.roll(sw, 500)
    # opening chime
    for j, m in enumerate([84, 88, 91, 96]):
        put(buf, bell(hz(m), 1.4, 0.035), chime - 0.32 + j * 0.08, pan=-0.5 + j * 0.3)
    for m, a in [(72, 0.14), (79, 0.09), (84, 0.08), (88, 0.05)]:
        put(buf, bell(hz(m), 3.8, a), chime, pan=0.05)
    # push-in swell
    s0, s1 = int((move[0] - 0.3) * SR), int((move[1] + 0.05) * SR)
    sn = rng.standard_normal(s1 - s0)
    sx = np.linspace(0, 1, s1 - s0)
    buf[s0:s1] += ((lowpass(sn, 2500) - lowpass(sn, 400)) * sx ** 3 * 0.12)[:, None]
    # title sparkles
    for j, m in enumerate([96, 100, 103, 108]):
        put(buf, bell(hz(m), 1.3, 0.025), burst + 0.15 + j * 0.06, pan=0.5 - j * 0.3)
    for j, m in enumerate([91, 96]):
        put(buf, musicbox(hz(m), 1.5, 0.03), burst + 0.6 + j * 0.25, pan=-0.3)
    # end-card chime
    for m, a in [(76, 0.07), (84, 0.05), (88, 0.035)]:
        put(buf, bell(hz(m), 3.0, a), final + 0.3, pan=0.0)

    buf[:, 0] = lowpass(buf[:, 0], 7000)
    buf[:, 1] = lowpass(buf[:, 1], 7000)
    rev = np.zeros_like(buf)
    for d, g in [(0.031, 0.35), (0.047, 0.31), (0.071, 0.27), (0.113, 0.22), (0.167, 0.18), (0.25, 0.13),
                 (0.37, 0.08)]:
        k = int(d * SR)
        rev[k:] += buf[:-k] * g
    buf = buf + 0.6 * rev[:, ::-1]
    room = lowpass(lowpass(rng.standard_normal(n), 300), 300) * 0.006
    buf += room[:, None]

    fade = np.ones(n)
    fade[: int(0.5 * SR)] = np.linspace(0, 1, int(0.5 * SR))
    fade[-int(1.6 * SR):] = np.linspace(1, 0, int(1.6 * SR)) ** 1.5
    buf *= fade[:, None]
    buf /= np.max(np.abs(buf)) + 1e-9
    buf *= 0.6
    pcm = (buf * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
