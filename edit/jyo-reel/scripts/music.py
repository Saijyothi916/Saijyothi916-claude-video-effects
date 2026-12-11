"""Soft royalty-free bed synthesized here: warm pad + gentle plucks, 88 bpm, I-vi-IV-V in D major."""
import numpy as np, wave, sys
sr = 48000; dur = float(sys.argv[2]); t = np.arange(int(sr * dur)) / sr
def hz(m): return 440 * 2 ** ((m - 69) / 12)
chords = [[62,66,69,73],[59,62,66,69],[55,59,62,66],[57,61,64,67]]  # Dmaj7 Bm7 Gmaj7 A6
bar = 60 / 88 * 4
pad = np.zeros_like(t); pl = np.zeros_like(t)
for i in range(int(dur / bar) + 1):
    c = chords[i % 4]; s0 = i * bar
    seg = (t >= s0) & (t < s0 + bar + 1.2)
    tt = t[seg] - s0
    envp = np.minimum(1, tt / 0.8) * np.exp(-np.maximum(0, tt - bar) * 3)
    for m in c:
        f = hz(m - 12)
        pad[seg] += envp * (np.sin(2*np.pi*f*tt) + 0.3*np.sin(2*np.pi*2*f*tt+0.3) + 0.12*np.sin(2*np.pi*3.01*f*tt)) / 4
    for k in range(8):  # eighth-note plucks, arpeggiated
        ts = s0 + k * bar / 8; m = c[[0,2,1,3,2,1,3,2][k]] + 12
        sg = (t >= ts) & (t < ts + 1.5); u = t[sg] - ts
        pl[sg] += 0.35 * np.exp(-u * 4.5) * np.sin(2*np.pi*hz(m)*u) * (1 - np.exp(-u * 400))
mix = 0.8 * pad + 0.5 * pl
# soft lowpass (one-pole) and fades
y = np.zeros_like(mix); a = np.exp(-2*np.pi*3500/sr); acc = 0
y = np.convolve(mix, np.ones(6)/6, mode="same")
fade = np.minimum(1, t / 1.5) * np.minimum(1, (dur - t) / 2.0)
y = y * fade; y /= np.max(np.abs(y)) + 1e-9; y *= 0.5
st = np.stack([y, np.roll(y, int(0.012 * sr))], 1)
w = wave.open(sys.argv[1], "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
w.writeframes((st * 32767).astype(np.int16).tobytes()); w.close()
