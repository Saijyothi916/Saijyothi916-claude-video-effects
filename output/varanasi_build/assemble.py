import subprocess, os, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve, butter, sosfilt
sys.path.insert(0, os.path.dirname(__file__))
from build import CLIPS, SEG, XF, B

SR = 48000
Ls = [c[2] for c in CLIPS]
offs = np.concatenate([[0], np.cumsum(Ls)[:-1]])
TOTAL = sum(Ls) + XF
N = int(TOTAL * SR)
t = np.arange(N) / SR
rng = np.random.default_rng(7)

# ---------- music: tanpura-style drone in D ----------
def pluck(freq, dur, amp=1.0):
    n = int(dur * SR); tt = np.arange(n) / SR
    sig = np.zeros(n)
    for k in range(1, 18):  # rich harmonics, jawari-like buzz
        a = (1 / k ** 0.9) * (1 + 0.6 * np.sin(2 * np.pi * (0.7 + 0.13 * k) * tt + k))
        sig += a * np.sin(2 * np.pi * freq * k * tt * (1 + 0.0004 * k) + rng.random() * 6)
    env = np.exp(-tt / (dur * 0.55)) * (1 - np.exp(-tt / 0.01))
    return amp * sig * env

music = np.zeros(N)
seq = [110.0, 146.83, 146.83, 73.42]  # Pa, Sa, Sa, low Sa
cyc = 1.6; k = 0; pos = 0.0
while pos < TOTAL:
    f = seq[k % 4]; s = int(pos * SR); p = pluck(f, 3.2, 0.9 if f != 73.42 else 1.2)
    e = min(N, s + len(p)); music[s:e] += p[:e - s]
    pos += cyc / 4; k += 1
music *= 0.05

# warm pad (D minor-ish open fifths), slow swell
pad = sum(np.sin(2 * np.pi * f * t + i) * a for i, (f, a) in enumerate([(73.42, 1), (110, .7), (146.83, .6), (220, .3), (293.66, .2)]))
pad *= 0.06 * (0.6 + 0.4 * np.sin(2 * np.pi * t / 9.0) ** 2)
music += pad

# low boom hits at key cuts (title, act 2, dusk, aarti, end)
def boom(at, amp=1.0):
    n = int(2.5 * SR); tt = np.arange(n) / SR
    f = 55 * np.exp(-tt * 1.2) + 35
    b = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 1.6) * amp
    s = int(at * SR); e = min(N, s + n); music[s:e] += 0.5 * b[:e - s]
for idx in [0, 7, 14, 16, 22]:
    boom(offs[idx] + (0.15 if idx == 0 else XF / 2), 1.0)

# frame-drum pulse building through the aarti section (~84 bpm)
def thump(at, amp):
    n = int(0.5 * SR); tt = np.arange(n) / SR
    d = np.sin(2 * np.pi * (90 * np.exp(-tt * 8) + 60) * tt) * np.exp(-tt * 9)
    d += 0.25 * rng.standard_normal(n) * np.exp(-tt * 40)
    s = int(at * SR); e = min(N, s + n); music[s:e] += amp * d[:e - s]
beat = 60 / 84; start = offs[14]; end = offs[22] + 0.5
x = start
while x < end:
    prog = (x - start) / (end - start)
    thump(x, 0.10 + 0.25 * prog)
    thump(x + beat * 0.75, 0.05 + 0.12 * prog)
    x += beat

# simple reverb
ir_n = int(2.2 * SR); ir = rng.standard_normal(ir_n) * np.exp(-np.arange(ir_n) / SR * 2.8)
ir /= np.sqrt((ir ** 2).sum())
wet = fftconvolve(music, ir)[:N]
music = 0.7 * music + 0.45 * wet
sos = butter(2, 9000, 'low', fs=SR, output='sos'); music = sosfilt(sos, music)

# ---------- native sound ----------
native = np.zeros((N, 2))
for i, c in enumerate(CLIPS):
    wav = f"{SEG}/{i:02d}.wav"
    if not os.path.exists(wav): continue
    sr, a = wavfile.read(wav); a = a.astype(np.float64) / 32768
    n = len(a); fade = int(0.25 * SR)
    env = np.ones(n); env[:fade] = np.linspace(0, 1, fade); env[-fade:] = np.linspace(1, 0, fade)
    a = a * env[:, None] * c[7]
    s = int(offs[i] * SR); e = min(N, s + n); native[s:e] += a[:e - s]

mix = np.stack([music, music], 1) * 0.9 + native * 0.8
# master fades
fi = int(0.6 * SR); fo = int(2.0 * SR)
mix[:fi] *= np.linspace(0, 1, fi)[:, None]; mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
mix /= max(1e-9, np.abs(mix).max()) / 0.9
wavfile.write(f"{B}/mix.wav", SR, (mix * 32767).astype(np.int16))

# ---------- video xfade chain ----------
inputs = []
for i in range(len(CLIPS)): inputs += ["-i", f"{SEG}/{i:02d}.mp4"]
inputs += ["-i", f"{B}/mix.wav"]
fc = []; prev = "[0:v]"
for i in range(1, len(CLIPS)):
    trans = "fadeblack" if i in (7, 14, 16, 22) else "fade"
    out = f"[x{i}]"
    fc.append(f"{prev}[{i}:v]xfade=transition={trans}:duration={XF}:offset={offs[i]:.3f}{out}")
    prev = out
fc.append(f"{prev}fade=t=in:st=0:d=0.5,fade=t=out:st={TOTAL-1.2:.3f}:d=1.2,format=yuv420p[v]")
fc.append(f"[{len(CLIPS)}:a]loudnorm=I=-14:TP=-1.5:LRA=11[a]")
out = sys.argv[1] if len(sys.argv) > 1 else f"{B}/varanasi.mp4"
cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
       "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high", "-pix_fmt", "yuv420p",
       "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-t", f"{TOTAL:.3f}", out]
subprocess.run(cmd, check=True)
print("done", out, TOTAL)
