"""Original devotional score, synthesized from scratch (no samples, no third-party audio => copyright-clean).

Stems (48 kHz stereo WAV in Music/):
  tanpura.wav  – Pa-Sa-Sa-Sa drone on D with jawari-like harmonic bloom
  flute.wav    – bansuri-style flute phrases in Raga Bhupali (D E F# A B)
  bells.wav    – temple bells (inharmonic partials) at scene changes and the final "Om Sai Ram"
  ambience.wav – soft temple room tone + distant birds at sunrise
"""
import json
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import fftconvolve, butter, sosfilt

EP = Path(__file__).resolve().parents[1]
SR = 48000
DUR = json.loads((EP / "episode.json").read_text())["video"]["duration"]
N = int(SR * DUR)
rng = np.random.default_rng(108)
SA = 146.83  # D3

def reverb(x, secs=2.8, wet=0.35, seed=1):
    r = np.random.default_rng(seed)
    n = int(SR * secs); t = np.arange(n) / SR
    ir = r.standard_normal((2, n)) * np.exp(-t * 6.9 / secs)
    ir = sosfilt(butter(2, 5000, "low", fs=SR, output="sos"), ir)
    ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True))
    mono = x if x.ndim == 1 else x.mean(0)
    w = np.stack([fftconvolve(mono, ir[c])[: len(mono)] for c in range(2)])
    dry = np.stack([mono, mono]) if x.ndim == 1 else x
    return dry * (1 - wet) + w * wet

def tanpura():
    out = np.zeros(N)
    cycle = [SA * 1.5 / 2, SA, SA, SA / 2]   # low Pa, Sa, Sa, low Sa
    t0, step = 0.0, 1.15
    k = 0
    while t0 < DUR:
        f = cycle[k % 4] * (1 + rng.normal(0, 0.0007))
        n = int(SR * 5.5); t = np.arange(n) / SR
        tone = np.zeros(n)
        for h in range(1, 28):
            amp = h ** -0.85
            bloom = 1 - np.exp(-t * (0.6 + h * 0.08)) if h > 3 else 1.0   # jawari: highs swell
            env = np.exp(-t * (0.55 + 0.035 * h)) * bloom
            tone += amp * env * np.sin(2 * np.pi * f * h * t + rng.uniform(0, 6.28))
        tone *= np.minimum(1, t / 0.008)
        s = int(t0 * SR); e = min(N, s + n)
        out[s:e] += tone[: e - s]
        t0 += step if k % 4 != 3 else step * 1.35
        k += 1
    return reverb(out / np.abs(out).max(), 3.0, 0.3, 2)

def flute_note(f0, dur, f_prev=None, vib=True):
    n = int(SR * dur); t = np.arange(n) / SR
    f = np.full(n, f0)
    if f_prev:  # meend: gentle glide from previous note
        g = int(min(0.18, dur * 0.3) * SR)
        f[:g] = f_prev + (f0 - f_prev) * (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, g)))
    if vib:
        depth = np.clip((t - 0.35) / 0.6, 0, 1) * 0.006
        f = f * (1 + depth * np.sin(2 * np.pi * 5.2 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.06 * np.sin(3 * ph)
    breath = rng.standard_normal(n)
    breath = sosfilt(butter(2, [f0 * 0.8, f0 * 3.5], "band", fs=SR, output="sos"), breath) * 0.5
    a = min(0.12, dur * 0.25); r = min(0.35, dur * 0.4)
    env = np.minimum(1, t / a) * np.minimum(1, (dur - t) / r).clip(0)
    env *= 1 + 0.25 * np.exp(-t * 8)  # soft chiff
    return (tone + breath) * env

def flute():
    D4 = 293.66
    sc = {"S": D4, "R": D4 * 9 / 8, "G": D4 * 5 / 4, "P": D4 * 3 / 2, "D": D4 * 5 / 3,
          "S'": D4 * 2, "R'": D4 * 9 / 4, ".D": D4 * 5 / 6, ".P": D4 * 3 / 4}
    # (start sec, [(swara, dur), ...])  – sparse phrases, rest under dense narration
    phrases = [
        (0.2, [("G", 1.1), ("P", 0.8), ("D", 1.6), ("P", 0.7), ("G", 2.2)]),
        (8.2, [("S'", 1.4), ("D", 0.8), ("P", 2.0)]),
        (20.0, [("G", 0.9), ("R", 0.7), ("S", 2.4)]),
        (32.0, [("P", 1.0), ("D", 0.8), ("S'", 2.6)]),
        (41.3, [("D", 0.8), ("P", 0.8), ("G", 1.8)]),
        (52.6, [("G", 0.9), ("P", 0.9), ("D", 1.0), ("S'", 1.4), ("D", 0.8), ("P", 1.1), ("G", 0.9), ("S", 2.6)]),
    ]
    out = np.zeros(N)
    for start, notes in phrases:
        t, prev = start, None
        for sw, d in notes:
            x = flute_note(sc[sw], d + 0.08, prev)
            s = int(t * SR); e = min(N, s + len(x)); out[s:e] += x[: e - s]
            t += d; prev = sc[sw]
    return reverb(out / np.abs(out).max(), 2.6, 0.38, 3)

def bell(f0, decay=4.5, n_s=7.0):
    n = int(SR * n_s); t = np.arange(n) / SR
    parts = [(0.5, 0.6, 1.3), (1.0, 1.0, 1.0), (1.19, 0.5, 1.1), (1.56, 0.45, 1.4), (2.0, 0.35, 1.8),
             (2.51, 0.25, 2.2), (3.01, 0.15, 2.7), (4.1, 0.08, 3.5)]
    x = np.zeros(n)
    for ratio, amp, dk in parts:
        beat = 1 + 0.15 * np.sin(2 * np.pi * rng.uniform(0.7, 2.5) * t)
        x += amp * beat * np.exp(-t * dk / decay * 2) * np.sin(2 * np.pi * f0 * ratio * t + rng.uniform(0, 6.28))
    x *= np.minimum(1, t / 0.002)
    return x

def bells():
    out = np.zeros(N)
    hits = [(0.0, 587, 0.55), (7.8, 880, 0.35), (19.8, 659, 0.3), (31.8, 880, 0.3), (44.8, 587, 0.35),
            (54.7, 587, 0.7), (55.5, 880, 0.45), (56.3, 1175, 0.3)]
    for t, f, g in hits:
        x = bell(f) * g; s = int(t * SR); e = min(N, s + len(x)); out[s:e] += x[: e - s]
    return reverb(out / np.abs(out).max(), 3.5, 0.45, 4)

def ambience():
    pink = np.cumsum(rng.standard_normal(N)) ; pink -= np.convolve(pink, np.ones(4800) / 4800, "same")
    room = sosfilt(butter(2, [80, 900], "band", fs=SR, output="sos"), rng.standard_normal(N)) * 0.6 + pink * 0.002
    out = room / np.abs(room).max() * 0.35
    # distant birds over the sunrise (0–9 s) and lightly later
    for t0 in list(np.sort(rng.uniform(0.3, 8.5, 9))) + [21.5, 33.2]:
        n = int(SR * rng.uniform(0.08, 0.16)); t = np.arange(n) / SR
        f = rng.uniform(2800, 4200) + 1200 * np.sin(2 * np.pi * rng.uniform(8, 14) * t)
        chirp = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / t[-1]) ** 2
        for rep in range(rng.integers(1, 4)):
            s = int((t0 + rep * 0.19) * SR); e = min(N, s + n); out[s:e] += 0.22 * chirp[: e - s]
    return reverb(out, 1.5, 0.5, 5)

if __name__ == "__main__":
    md = EP / "Music"
    for name, fn in [("tanpura", tanpura), ("flute", flute), ("bells", bells), ("ambience", ambience)]:
        x = fn(); x = x / (np.abs(x).max() + 1e-9) * 0.9
        sf.write(md / f"{name}.wav", x.T.astype(np.float32), SR, subtype="PCM_24")
        print("wrote", name)
