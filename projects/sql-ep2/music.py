"""Soft original ambient pad + music-box arpeggio (no samples, royalty free). usage: music.py out.wav seconds"""
import sys, wave, numpy as np
sr = 48000; dur = float(sys.argv[2]); n = int(sr * dur); t = np.arange(n) / sr
def hz(m): return 440 * 2 ** ((m - 69) / 12)
chords = [[48, 55, 59, 64], [45, 52, 55, 60], [41, 48, 52, 57], [43, 50, 55, 59]]   # Cmaj7 Am7 Fmaj7 G
L = 4.8; out = np.zeros(n)
for ci in range(int(dur / L) + 1):
    ch = chords[ci % 4]; s0 = int(ci * L * sr); s1 = min(n, int((ci + 1) * L * sr + 1.2 * sr))
    if s0 >= n: break
    tt = np.arange(s1 - s0) / sr
    env = np.minimum(1, tt / 1.2) * np.clip(1 - (tt - L) / 1.2, 0, 1)
    for m in ch:
        f = hz(m + 12)
        out[s0:s1] += env * (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * 2 * f * tt + 0.3)) * 0.12
    # music-box arpeggio, 8th notes at 100 bpm
    step = 0.3
    for k in range(int(L / step)):
        m = ch[[0, 1, 2, 3, 2, 1, 3, 2][k % 8]] + 24; a0 = s0 + int(k * step * sr); a1 = min(n, a0 + int(1.2 * sr))
        if a0 >= n: break
        ta = np.arange(a1 - a0) / sr
        out[a0:a1] += np.exp(-ta * 5) * np.sin(2 * np.pi * hz(m) * ta) * 0.05
fade = np.minimum(1, t / 1.5) * np.minimum(1, (dur - t) / 1.5)
out *= fade; out /= np.abs(out).max(); out *= 0.5
st = np.stack([out, np.roll(out, 240)], 1)
w = wave.open(sys.argv[1], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
w.writeframes((st * 32767).astype(np.int16).tobytes()); w.close()
