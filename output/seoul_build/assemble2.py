import subprocess, os, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve, butter, sosfilt
sys.path.insert(0, os.path.dirname(__file__))
from build2 import CLIPS, SEG, XF, B

SR = 48000
Ls = [c[2] for c in CLIPS]
offs = np.concatenate([[0], np.cumsum(Ls)[:-1]])
TOTAL = sum(Ls) + XF
N = int(TOTAL * SR); t = np.arange(N) / SR
rng = np.random.default_rng(3)
BPM = 100; BEAT = 60 / BPM; BAR = 4 * BEAT
NIGHT = offs[20]          # breakdown into "after dark"
END = offs[len(CLIPS) - 1]
INTRO = offs[1] - BEAT * 0  # drums enter with the first palace cut (3.6s)

def add(buf, at, sig, amp=1.0):
    s = int(at * SR)
    if s >= N: return
    e = min(N, s + len(sig)); buf[s:e] += amp * sig[:e - s]

def env(n, a=0.005, d=0.3):
    tt = np.arange(n) / SR
    return (1 - np.exp(-tt / a)) * np.exp(-tt / d)

def lp(x, fc, order=2): return sosfilt(butter(order, fc, 'low', fs=SR, output='sos'), x)
def hp(x, fc, order=2): return sosfilt(butter(order, fc, 'high', fs=SR, output='sos'), x)
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)

def kick():
    n = int(.45 * SR); tt = np.arange(n) / SR
    f = 48 + 90 * np.exp(-tt * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 7)
def snare():
    n = int(.3 * SR); tt = np.arange(n) / SR
    return bp(rng.standard_normal(n), 1500, 7000) * np.exp(-tt * 18) * .8 + np.sin(2*np.pi*190*tt) * np.exp(-tt * 25) * .5
def hat(open_=False):
    n = int((.2 if open_ else .06) * SR); tt = np.arange(n) / SR
    return hp(rng.standard_normal(n), 8000) * np.exp(-tt * (12 if open_ else 60))
K, Sn, Hc, Ho = kick(), snare(), hat(), hat(True)

def saw(f, n, det=0.0):
    tt = np.arange(n) / SR; out = np.zeros(n)
    for k in range(1, 12): out += np.sin(2 * np.pi * f * (1 + det) * k * tt) / k
    return out

# chords: C - G - Am - F (one bar each)
def m2f(m): return 440 * 2 ** ((m - 69) / 12)
CH = [[48, 52, 55, 60, 64], [43, 50, 55, 59, 62], [45, 52, 57, 60, 64], [41, 48, 53, 57, 60]]
ROOT = [36, 31, 33, 29]

drums = np.zeros(N); bass = np.zeros(N); pad = np.zeros(N); arp = np.zeros(N); fx = np.zeros(N)
side = np.ones(N)
nbars = int(np.ceil(TOTAL / BAR)) + 1
for b in range(nbars):
    t0 = b * BAR; ci = b % 4
    # pad every bar (whole song)
    n = int(BAR * SR) + int(.6 * SR)
    p = sum(saw(m2f(m), n, d) for m in CH[ci] for d in (-0.003, 0.003))
    pad_env = np.minimum(1, np.arange(n) / (.25 * SR)) * np.minimum(1, (n - np.arange(n)) / (.6 * SR))
    add(pad, t0, lp(p, 1800) * pad_env, .018)
    for q in range(16):  # 16th-note arp
        at = t0 + q * BEAT / 4
        notes = CH[ci][1:] + [CH[ci][2] + 12]
        m = notes[(q * 3) % len(notes)] + 12
        nn = int(.35 * SR); tt = np.arange(nn) / SR
        s = (np.sin(2 * np.pi * m2f(m) * tt) + .3 * np.sin(4 * np.pi * m2f(m) * tt)) * env(nn, .002, .12)
        add(arp, at, s, .10 if q % 4 == 0 else .065)
    for q in range(4):
        at = t0 + q * BEAT
        in_night_break = NIGHT - BAR <= at < NIGHT + 0.0
        drums_on = INTRO - 0.05 <= at < END + BAR * 0.5 and not in_night_break
        if drums_on:
            add(drums, at, K, 1.0)
            sc = int(at * SR); e = min(N, sc + int(.3 * SR))
            if sc < N: side[sc:e] = np.minimum(side[sc:e], 0.35 + 0.65 * np.linspace(0, 1, e - sc) ** .6)
            if q in (1, 3): add(drums, at, Sn, .55)
            add(drums, at + BEAT / 2, Ho if q == 3 else Hc, .22)
            add(drums, at, Hc, .12)
            # bass: 8th pulses on the root
            for e8 in (0, .5):
                nn = int(BEAT / 2 * SR * .9); tt = np.arange(nn) / SR
                f = m2f(ROOT[ci] + (12 if (q == 3 and e8) else 0))
                bsig = np.tanh(1.6 * (np.sin(2 * np.pi * f * tt) + .35 * np.sin(4 * np.pi * f * tt))) * env(nn, .004, .18)
                add(bass, at + e8 * BEAT, bsig, .32)

# risers into the drop (title->palace) and into the night section, booms on hits
def riser(end_at, dur):
    n = int(dur * SR); tt = np.arange(n) / SR
    noise = rng.standard_normal(n)
    sig = np.zeros(n); chunks = 40
    for k in range(chunks):
        a, b2 = k * n // chunks, (k + 1) * n // chunks
        fc = 400 + 9000 * (k / chunks) ** 2
        sig[a:b2] = lp(noise, fc)[a:b2]
    add(fx, end_at - dur, sig * (tt / dur) ** 2, .25)
def boom(at):
    n = int(2.2 * SR); tt = np.arange(n) / SR
    f = 40 + 60 * np.exp(-tt * 3)
    add(fx, at, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 1.8), .7)
riser(INTRO, BAR * 0.75); boom(INTRO)
riser(NIGHT, BAR); boom(NIGHT)
boom(END)

music = drums * 0.9 + bass * side + pad * side + arp * (0.6 + 0.4 * side) + fx
# soft intro: arp/pad only before INTRO, filtered
ir_n = int(1.6 * SR); ir = rng.standard_normal(ir_n) * np.exp(-np.arange(ir_n) / SR * 3.5); ir /= np.sqrt((ir ** 2).sum())
music = music + 0.22 * fftconvolve(arp + pad, ir)[:N]
music = lp(hp(music, 30), 15000)

native = np.zeros(N)
for i, c in enumerate(CLIPS):
    wav = f"{SEG}/{i:02d}.wav"
    if not os.path.exists(wav): continue
    sr, a = wavfile.read(wav); a = a.astype(np.float64).mean(1) / 32768
    n = len(a); f = int(.15 * SR); e_ = np.ones(n); e_[:f] = np.linspace(0, 1, f); e_[-f:] = np.linspace(1, 0, f)
    add(native, offs[i], a * e_ * c[7])

mix = np.stack([music, music], 1)
# a touch of stereo width on the arp via tiny delay
d = int(.012 * SR); mix[d:, 1] += 0.15 * arp[:-d] * 0.6; mix[:, 0] += 0.15 * arp * 0.6
mix += native[:, None] * 0.8
fi = int(.3 * SR); fo = int(2.0 * SR)
mix[:fi] *= np.linspace(0, 1, fi)[:, None]; mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
mix /= max(1e-9, np.abs(mix).max()) / 0.9
wavfile.write(f"{B}/mix.wav", SR, (mix * 32767).astype(np.int16))

inputs = []
for i in range(len(CLIPS)): inputs += ["-i", f"{SEG}/{i:02d}.mp4"]
inputs += ["-i", f"{B}/mix.wav"]
TR = {1: "fadewhite", 4: "smoothleft", 12: "zoomin", 13: "smoothup", 17: "smoothleft", 20: "fadeblack",
      23: "zoomin", 28: "smoothleft", 32: "fadeblack"}
fc = []; prev = "[0:v]"
for i in range(1, len(CLIPS)):
    fc.append(f"{prev}[{i}:v]xfade=transition={TR.get(i, 'fade')}:duration={XF}:offset={offs[i]:.3f}[x{i}]")
    prev = f"[x{i}]"
fc.append(f"{prev}fade=t=in:st=0:d=0.4,fade=t=out:st={TOTAL-1.0:.3f}:d=1.0,format=yuv420p[v]")
fc.append(f"[{len(CLIPS)}:a]loudnorm=I=-14:TP=-1.5:LRA=11[a]")
out = sys.argv[1] if len(sys.argv) > 1 else f"{B}/seoul.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
    "-c:v", "libx264", "-preset", "slow", "-b:v", "11M", "-maxrate", "15M", "-bufsize", "22M", "-profile:v", "high",
    "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
    "-t", f"{TOTAL:.3f}", out], check=True)
print("done", out, TOTAL)
