#!/usr/bin/env python3
"""Voice enhancement + synthesized SFX + soft music bed + mastering to -14 LUFS / -1 dBTP.
Writes voice.wav, sfx.wav, music.wav, mix_master.wav. Voice is processed, never replaced."""
import os, sys, json, math, re, subprocess, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
SR = 48000
run = lambda *a: subprocess.run(list(a), check=True, capture_output=True, text=True)

# ---------- 1. voice chain (natural: EQ, light denoise, de-ess, compression) ----------
VOICE = ("highpass=f=75:poles=2,"
         "afftdn=nr=8:nf=-52:tn=1,"                       # gentle broadband / fan noise reduction
         "equalizer=f=280:t=q:w=1.1:g=-2.5,"               # boxiness / room build-up
         "lowshelf=f=160:g=1.5,"                           # warmth & depth
         "equalizer=f=3300:t=q:w=1.0:g=2.8,"               # presence, articulation
         "highshelf=f=9500:g=1.8,"                         # air / crispness
         "deesser=i=0.35:m=0.5:f=0.5,"
         "acompressor=threshold=-22dB:ratio=3:attack=6:release=110:makeup=3:knee=4,"
         "acompressor=threshold=-10dB:ratio=6:attack=2:release=60")  # catch peaks
run('ffmpeg', '-v', 'error', '-y', '-i', 'voice_raw.wav', '-af', VOICE, '-ar', str(SR), '-ac', '1', '-c:a', 'pcm_f32le', 'voice.wav')

def read(p):
    out = run('ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-')
    return None
def load(p):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(b, np.float32).copy()
def save(p, x):
    x = np.clip(x, -1, 1); st = x if x.ndim == 2 else np.stack([x, x], 1)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_f32le', p],
                   input=st.astype(np.float32).tobytes(), check=True)

voice = load('voice.wav'); N = len(voice); dur = N / SR
rng = np.random.default_rng(7)

# ---------- 2. sound effects, synthesized (no third-party samples) ----------
def lp(x, a):  # one-pole low-pass, a in (0,1)
    y = np.empty_like(x); s = 0.0
    for i in range(len(x)): s += a * (x[i] - s); y[i] = s
    return y
def env(n, att, dec):
    t = np.arange(n) / SR; return np.minimum(1, t / att) * np.exp(-np.maximum(0, t - att) / dec)
def whoosh(d=0.42, up=True):
    n = int(d * SR); t = np.arange(n) / SR; nz = rng.standard_normal(n)
    # sweeping band: difference of two low-passes with moving cutoff
    f = (np.linspace(400, 4200, n) if up else np.linspace(4200, 400, n))
    out = np.zeros(n); s1 = s2 = 0.0
    for i in range(n):
        a1 = 1 - math.exp(-2 * math.pi * f[i] * 1.6 / SR); a2 = 1 - math.exp(-2 * math.pi * f[i] * 0.6 / SR)
        s1 += a1 * (nz[i] - s1); s2 += a2 * (nz[i] - s2); out[i] = s1 - s2
    e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    return out * e / (np.abs(out).max() + 1e-9)
def impact(d=0.9):
    n = int(d * SR); t = np.arange(n) / SR
    f = 46 + 50 * np.exp(-t / 0.05); ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * env(n, 0.003, 0.22)
    click = lp(rng.standard_normal(n), 0.25) * env(n, 0.001, 0.018) * 0.6
    tail = lp(rng.standard_normal(n), 0.04) * env(n, 0.01, 0.35) * 0.5
    x = body + click + tail; return x / np.abs(x).max()
def pop(d=0.12, f0=700, f1=1300):
    n = int(d * SR); t = np.arange(n) / SR; f = np.linspace(f0, f1, n)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.035); return x / np.abs(x).max()
def tick(d=0.05):
    n = int(d * SR); x = (np.sin(2 * np.pi * 2400 * np.arange(n) / SR) + 0.5 * rng.standard_normal(n) * 0.3) * env(n, 0.0005, 0.008)
    return x / np.abs(x).max()

sys.argv = ['x']; sys.path.insert(0, HERE)
import reel
T = reel.T; FX = {d['fx']: d for d in reel.FX}
EV = []   # (time, sound, gain dB relative to -1 dBFS peak)
for k in ('thousands', 'choose', 'five', 'cakes', 't22', 'post'): EV.append((T[k], 'impact', -17))
EV.append((T['meta'] - 0.03, 'impact', -14))
for k in ('why', 'decide', 'kani'): EV.append((T[k] - 0.12, 'whoosh', -20))
EV += [(T['insta'] - 0.15, 'whoosh', -22), (T['hyd'] - 0.15, 'whoosh', -21), (T['magic'] - 0.22, 'whoosh', -21),
       (T['area'] - 0.55, 'whoosh', -23)]
for k in ('area', 'age', 'interests'): EV.append((T[k], 'tick', -22))
EV.append((T['ad1'], 'pop', -21))
m = FX['messages']; dm = m['end'] - m['start']; g = min(0.4, dm * 0.75 / 2)
EV += [(m['start'] + 0.13, 'pop', -20), (m['start'] + 0.13 + g, 'pop', -20)]
hs = FX['huge-strike']; EV.append((hs['start'] + float(hs['at']), 'impact', -16))
LIB = {'impact': impact(), 'whoosh': whoosh(), 'pop': pop(), 'tick': tick()}
sfx = np.zeros(N)
for t0, nm, gdb in EV:
    s = LIB[nm]; i = int(t0 * SR); j = min(N, i + len(s))
    if i < N: sfx[i:j] += s[:j - i] * 10 ** ((gdb - 3) / 20)
save('sfx.wav', sfx)

# ---------- 3. soft music bed (synthesized, license-free) ----------
bpm = 92; beat = 60 / bpm; bar = beat * 4
chords = [[57, 60, 64, 69], [53, 57, 60, 65], [48, 52, 55, 60], [55, 59, 62, 67]]   # Am F C G
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
t = np.arange(N) / SR; mus = np.zeros((N, 2))
for bi in range(int(dur / bar) + 2):
    ch = chords[bi % 4]; b0 = bi * bar; i0 = int(b0 * SR); i1 = min(N, int((b0 + bar + 0.6) * SR))
    if i0 >= N: break
    tt = t[i0:i1] - b0; e = np.minimum(1, tt / 0.6) * np.exp(-np.maximum(0, tt - bar) / 0.3)
    for k, note in enumerate(ch):     # warm pad: detuned sines
        for det, pan in ((-0.12, 0.3), (0.12, 0.7)):
            w = np.sin(2 * np.pi * hz(note) * (1 + det / 100) * tt + k) * 0.06 * e
            mus[i0:i1, 0] += w * (1 - pan); mus[i0:i1, 1] += w * pan
    for s8 in range(8):               # soft pluck arpeggio
        nt = ch[[0, 2, 1, 3, 2, 1, 3, 2][s8]] + 12; p0 = b0 + s8 * beat / 2; j0 = int(p0 * SR); j1 = min(N, j0 + int(0.5 * SR))
        if j0 >= N: break
        ttt = np.arange(j1 - j0) / SR
        w = (np.sin(2 * np.pi * hz(nt) * ttt) + 0.3 * np.sin(4 * np.pi * hz(nt) * ttt)) * np.exp(-ttt / 0.14) * np.minimum(1, ttt / 0.004) * 0.05
        pan = 0.35 + 0.3 * (s8 % 2); mus[j0:j1, 0] += w * (1 - pan); mus[j0:j1, 1] += w * pan
    for q in range(4):                # soft kick on 1 and 3, very low
        if q % 2: continue
        k0 = int((b0 + q * beat) * SR); k1 = min(N, k0 + int(0.25 * SR))
        if k0 >= N: break
        kt = np.arange(k1 - k0) / SR; kk = np.sin(2 * np.pi * (50 + 60 * np.exp(-kt / 0.03)) * kt) * np.exp(-kt / 0.09) * 0.12
        mus[k0:k1] += kk[:, None]
fade = np.minimum(1, t / 1.2) * np.minimum(1, (dur - t) / 1.5)
mus *= fade[:, None]; mus /= np.abs(mus).max()
save('music.wav', mus)

# ---------- 4. mix: music ducked under the voice, then 2-pass loudnorm ----------
mixf = ("[0:a]aformat=channel_layouts=stereo,asplit=2[v][sc];"
        "[2:a]volume=-27dB[mraw];[mraw][sc]sidechaincompress=threshold=0.02:ratio=6:attack=20:release=350:makeup=1[m];"
        "[1:a]volume=0dB[s];[v][s][m]amix=inputs=3:normalize=0:duration=first,highpass=f=40[mix]")
run('ffmpeg', '-v', 'error', '-y', '-i', 'voice.wav', '-i', 'sfx.wav', '-i', 'music.wav', '-filter_complex', mixf, '-map', '[mix]', '-c:a', 'pcm_f32le', 'mix.wav')
p1 = subprocess.run(['ffmpeg', '-hide_banner', '-i', 'mix.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json', '-f', 'null', '-'],
                    capture_output=True, text=True).stderr
js = json.loads(p1[p1.rindex('{'):p1.rindex('}') + 1])
ln = (f"loudnorm=I=-14:TP=-1.5:LRA=7:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
      f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
run('ffmpeg', '-v', 'error', '-y', '-i', 'mix.wav', '-af', ln + ',alimiter=limit=0.89:attack=1:release=50:level=false', '-ar', str(SR), '-c:a', 'pcm_s24le', 'mix_master.wav')
print('events', len(EV), 'first pass', js['input_i'], js['input_tp'])
