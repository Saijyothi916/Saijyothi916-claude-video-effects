"""Lay out the narration on a timeline, write SRT + styled ASS captions and a music bed.

usage: python build_audio.py <vo_dir> <narration.txt> <out_dir>
vo_dir holds NN.wav per sentence (already slowed / at 48 kHz).
"""
import json
import os
import re
import sys

import numpy as np
import soundfile as sf

vo_dir, narration, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
SR = 48000
LEAD, GAP, SCENE_GAP, TAIL = 2.5, 0.9, 2.0, 6.5
if os.environ.get("GAPS"):  # e.g. GAPS=0.4,0.5,0.6,1.5 for a short reel
    LEAD, GAP, SCENE_GAP, TAIL = map(float, os.environ["GAPS"].split(","))
VERTICAL = os.environ.get("VERTICAL") == "1"  # 1080x1920 captions for a 9:16 reel

rows = [l.split("|", 1) for l in open(narration, encoding="utf8").read().strip().split("\n")]

# ---------- narration timeline ----------
t = LEAD
cues, clips = [], []
for i, (scene, text) in enumerate(rows):
    wav, sr = sf.read(os.path.join(vo_dir, f"{i:02d}.wav"), dtype="float32")
    assert sr == SR, sr
    dur = len(wav) / SR
    cues.append({"i": i, "scene": int(scene), "start": t, "end": t + dur, "text": text})
    clips.append((t, wav))
    nxt = rows[i + 1][0] if i + 1 < len(rows) else None
    t += dur + (SCENE_GAP if nxt and nxt != scene else GAP)
total = cues[-1]["end"] + TAIL
voice = np.zeros(int(total * SR) + 1, dtype=np.float32)
for start, wav in clips:
    a = int(start * SR)
    voice[a:a + len(wav)] += wav
voice *= 0.89 / max(1e-6, np.abs(voice).max())  # peak about -1 dBFS
sf.write(os.path.join(out, "voiceover_telugu.wav"), voice, SR)

scenes = {}
for c in cues:
    s = scenes.setdefault(c["scene"], [c["start"], c["end"]])
    s[1] = c["end"]
json.dump({"total": total, "cues": cues, "scenes": scenes}, open(os.path.join(out, "timeline.json"), "w", encoding="utf8"),
          ensure_ascii=False, indent=1)


# ---------- captions ----------
def ts(x, sep=","):
    h, m = int(x // 3600), int(x % 3600 // 60)
    s = x % 60
    return f"{h:02d}:{m:02d}:{int(s):02d}{sep}{int(round((s % 1) * 1000)):03d}"


def wrap(text, width=24 if VERTICAL else 30):
    """At most two lines, broken at the space nearest the middle."""
    if len(text) <= width:
        return [text]
    mid = len(text) // 2
    spaces = [m.start() for m in re.finditer(" ", text)]
    cut = min(spaces, key=lambda p: abs(p - mid))
    return [text[:cut].strip(), text[cut:].strip()]


with open(os.path.join(out, "chinna_uduta_telugu.srt"), "w", encoding="utf8") as f:
    for n, c in enumerate(cues, 1):
        f.write(f"{n}\n{ts(c['start'])} --> {ts(c['end'] + 0.3)}\n" + "\n".join(wrap(c["text"])) + "\n\n")

GOLD = r"{\c&H3FC8F5&}"  # warm gold (#F5C83F), ASS colours are BGR
WHITE = r"{\c&HFFFFFF&}"
KEY = ["శ్రీరాముడికి", "శ్రీరాముడు", "రామసేతువును", "హనుమంతుడు", "ఉడుతను", "ఉడుత", "భక్తిని", "భక్తి",
       "సహాయాన్ని", "సహాయం", "గొప్పగా", "గొప్పది", "గొప్ప", "ప్రేమగా", "ప్రేమ", "సంకల్పం", "జై శ్రీరామ్"]
pat = re.compile("|".join(sorted(map(re.escape, KEY), key=len, reverse=True)))

ass = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {1080 if VERTICAL else 1920}", f"PlayResY: {1920 if VERTICAL else 1080}", "WrapStyle: 2", "",
       "[V4+ Styles]",
       "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
       "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, "
       "MarginV, Encoding",
       ("Style: Cap,Noto Sans Telugu,62,&H00FFFFFF,&H00FFFFFF,&H64000000,&H8C000000,1,0,0,0,100,100,0,0,1,2.2,2.5,2,60,60,520,1"
        if VERTICAL else
        "Style: Cap,Noto Sans Telugu,66,&H00FFFFFF,&H00FFFFFF,&H64000000,&H8C000000,1,0,0,0,100,100,0,0,1,2.2,2.5,2,160,160,95,1"),
       "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
for c in cues:
    text = c["text"].replace("🙏", "").strip()
    lines = [pat.sub(lambda m: GOLD + m.group(0) + WHITE, l) for l in wrap(text)]
    ass.append(f"Dialogue: 0,{ts(c['start'], '.')[:-1]},{ts(c['end'] + 0.3, '.')[:-1]},Cap,,0,0,0,,"
               rf"{{\fad(180,180)}}" + r"\N".join(lines))
open(os.path.join(out, "captions.ass"), "w", encoding="utf8").write("\n".join(ass) + "\n")

# ---------- original music bed: tanpura drone + soft string pad + bansuri-like motif ----------
rng = np.random.default_rng(3)
n = len(voice)
tt = np.arange(n) / SR
music = np.zeros(n, dtype=np.float32)
SA = 146.83  # D


def pluck(f0, dur=3.4):
    k = np.arange(int(dur * SR)) / SR
    sig = np.zeros_like(k)
    for h in range(1, 14):  # bright, buzzing harmonics that decay slowly (jawari)
        amp = (1 / h ** 0.9) * np.exp(-k * (0.6 + 0.12 * h))
        sig += amp * np.sin(2 * np.pi * f0 * h * k * (1 + 0.0004 * h) + rng.uniform(0, 6.28))
    return sig * np.minimum(1, k * 80)


cycle = [SA * 1.5 / 2, SA, SA, SA / 2]  # Pa, Sa, Sa, low Sa
step = 0.95
p = 0.0
j = 0
while p < total:
    s = pluck(cycle[j % 4])
    a = int(p * SR)
    seg = s[: max(0, n - a)]
    music[a:a + len(seg)] += 0.06 * seg
    p += step if j % 4 != 3 else step * 1.6
    j += 1

# slow string pad: Sa-Pa-Sa chord, breathing
pad = sum(np.sin(2 * np.pi * f * tt + ph) for f, ph in [(SA, 0), (SA * 1.5, 1.1), (SA * 2, 2.0), (SA * 3, 0.4)])
pad *= 0.018 * (0.6 + 0.4 * np.sin(2 * np.pi * tt / 11))
music += pad.astype(np.float32)


def flute(start, notes):
    """Soft breathy flute line; notes = [(ratio, beats)], one beat = 0.55 s."""
    global music
    pos = start
    for ratio, beats in notes:
        d = beats * 0.55
        k = np.arange(int(d * SR)) / SR
        vib = 1 + 0.006 * np.sin(2 * np.pi * 5.2 * k) * np.minimum(1, k / 0.35)
        ph = 2 * np.pi * np.cumsum(SA * 2 * ratio * vib) / SR
        tone = np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.08 * np.sin(3 * ph)
        tone += 0.05 * rng.standard_normal(len(k))  # breath
        env = np.minimum(1, k / 0.08) * np.minimum(1, (d - k) / 0.12)
        a = int(pos * SR)
        seg = (0.05 * tone * env).astype(np.float32)[: max(0, n - a)]
        music[a:a + len(seg)] += seg
        pos += d


# original motif in a Mohanam-like pentatonic (S R G P D)
S, R, G, P, D, S2 = 1, 9 / 8, 5 / 4, 3 / 2, 5 / 3, 2
motif = [(G, 1), (P, 1), (D, 2), (P, 1), (G, 1), (R, 2), (S, 3)]
motif2 = [(P, 1), (D, 1), (S2, 2), (D, 1), (P, 1), (G, 1), (R, 1), (G, 3)]
flute(0.2, motif)
LAST = max(scenes)  # blessing scene = LAST - 1 (5 in the original 6-scene script, 6 in the 7-scene v3)
sc5 = scenes[LAST - 1][0]
flute(sc5 - 1.6, motif2)
flute(scenes[LAST][1] + 0.3, motif)

fade = np.minimum(1, tt / 2.5) * np.minimum(1, (total - tt) / 4.0)
music *= fade.astype(np.float32)
music *= 0.5 / max(1e-6, np.abs(music).max())
sf.write(os.path.join(out, "music_bed.wav"), music, SR)
print(f"total {total:.2f}s  ({int(total // 60)}:{total % 60:05.2f})")
for k, (a, b) in scenes.items():
    print(f"scene {k}: {a:6.2f} -> {b:6.2f}")
