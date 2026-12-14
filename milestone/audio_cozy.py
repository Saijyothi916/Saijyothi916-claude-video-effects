"""Cozy lo-fi sound bed for the candle-lit flat-lay reel (all synthesized,
no samples): warm electric-piano chords, soft bass, music-box sparkles,
vinyl crackle and room tone, plus cues: ribbon whoosh, opening chime,
push-in swell, title sparkle and a closing chime."""
import wave

import numpy as np

from audio_100_followers import SR, hz, bell, musicbox, put, lowpass

def epiano(f, dur, amp):
    t = np.arange(int(dur * SR)) / SR
    trem = 1 + 0.12 * np.sin(2 * np.pi * 4.2 * t)
    body = np.sin(2 * np.pi * f * t + 0.6 * np.sin(2 * np.pi * f * t) * np.exp(-t * 3))
    tine = 0.25 * np.sin(2 * np.pi * f * 4.0 * t) * np.exp(-t * 9)
    env = np.exp(-t * 0.9) * np.minimum(t / 0.006, 1)
    rel = np.ones_like(t)
    nr = int(0.25 * SR)
    rel[-nr:] = np.linspace(1, 0, nr)
    return amp * (body + tine) * env * trem * rel

def make_audio(path, dur, chime, untie, move, burst, final):
    n = int(dur * SR)
    buf = np.zeros((n, 2))
    rng = np.random.default_rng(11)
    beat = 60 / 72.0  # slow, relaxed
    # Fmaj9 | Em7 | Dm9 | Cmaj7(add9) – warm, nostalgic
    prog = [[53, 57, 60, 64, 67], [52, 55, 59, 62, 66], [50, 53, 57, 60, 64], [48, 52, 55, 59, 62]]
    bars = int(dur / (beat * 2)) + 1
    for b in range(bars):
        ch = prog[b % 4]
        at = b * beat * 2
        for j, m in enumerate(ch[1:]):
            put(buf, epiano(hz(m), beat * 2.2, 0.06), at + j * 0.022, pan=-0.3 + 0.15 * j)
        put(buf, epiano(hz(ch[0] - 12), beat * 2.2, 0.10), at, pan=0.0)
        # a soft off-beat re-voice
        for j, m in enumerate(ch[2:4]):
            put(buf, epiano(hz(m + 12), beat * 0.9, 0.025), at + beat * 1.5 + j * 0.03, pan=0.4)
    # music-box sparkle melody on top, entering after the reveal
    mel = [76, 79, 81, 79, 76, 74, 72, 74, 76, 79, 84, 83]
    for j, m in enumerate(mel):
        at = move[1] - 0.2 + j * beat * 0.5
        if at < dur - 0.8:
            put(buf, musicbox(hz(m), 1.3, 0.035), at, pan=0.3 * np.sin(j))

    # cues
    w0, w1 = int((untie[0] - 0.1) * SR), int((untie[1] + 0.2) * SR)
    noise = rng.standard_normal(w1 - w0)
    nb = lowpass(noise, 1600) - lowpass(noise, 280)
    x = np.linspace(0, 1, w1 - w0)
    sw = nb * np.sin(np.pi * x) ** 2 * 0.18
    buf[w0:w1, 0] += sw
    buf[w0:w1, 1] += np.roll(sw, 400)
    for j, m in enumerate([84, 88, 91, 95, 96, 100]):
        put(buf, bell(hz(m), 1.2, 0.04), chime - 0.45 + j * 0.07, pan=-0.6 + j * 0.24)
    for m, a in [(72, 0.17), (79, 0.11), (84, 0.09), (88, 0.06)]:
        put(buf, bell(hz(m), 3.5, a), chime, pan=0.1)
    # push-in swell (rising filtered noise)
    s0, s1 = int((move[0] - 0.4) * SR), int((move[1] + 0.05) * SR)
    sn = rng.standard_normal(s1 - s0)
    sx = np.linspace(0, 1, s1 - s0)
    swell = (lowpass(sn, 3000) - lowpass(sn, 500)) * sx ** 3 * 0.22
    buf[s0:s1] += swell[:, None]
    for j, m in enumerate([96, 100, 103, 108]):
        put(buf, bell(hz(m), 1.2, 0.03), burst + j * 0.05, pan=0.5 - j * 0.3)
    for m, a in [(76, 0.08), (84, 0.06)]:
        put(buf, bell(hz(m), 2.5, a), final + 0.15, pan=-0.1)

    # lo-fi warmth: gentle low-pass on the music
    buf[:, 0] = lowpass(buf[:, 0], 5200)
    buf[:, 1] = lowpass(buf[:, 1], 5200)
    # room reverb
    rev = np.zeros_like(buf)
    for d, g in [(0.029, 0.34), (0.043, 0.30), (0.067, 0.26), (0.109, 0.2), (0.157, 0.16), (0.23, 0.1)]:
        k = int(d * SR)
        rev[k:] += buf[:-k] * g
    buf = buf + 0.55 * rev[:, ::-1]

    # vinyl crackle + soft room tone
    hiss = lowpass(rng.standard_normal(n), 3500) * 0.004
    crackle = np.zeros(n)
    idx = rng.integers(0, n, int(dur * 18))
    crackle[idx] = rng.uniform(-1, 1, len(idx)) * rng.uniform(0.02, 0.09, len(idx))
    crackle = crackle - lowpass(crackle, 900)
    room = lowpass(lowpass(rng.standard_normal(n), 220), 220) * 0.02
    bed = hiss + crackle + room
    buf += np.c_[bed, np.roll(bed, 211)]

    fade = np.ones(n)
    fade[: int(0.6 * SR)] = np.linspace(0, 1, int(0.6 * SR))
    fade[-int(1.3 * SR):] = np.linspace(1, 0, int(1.3 * SR)) ** 1.5
    buf *= fade[:, None]
    buf /= np.max(np.abs(buf)) + 1e-9
    buf *= 0.62
    pcm = (buf * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
