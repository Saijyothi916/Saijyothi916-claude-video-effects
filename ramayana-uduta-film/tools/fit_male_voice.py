"""Fit the male narration into the existing caption timing and shape the delivery per scene.

usage: python fit_male_voice.py <male_sentence_dir> <out.wav>
Reads audio/timeline.json (the approved 2:33 caption timing). Every sentence NN.wav is
time-stretched (rubberband, pitch kept) to exactly its cue length and placed at its cue start,
so the SRT and the burned-in captions stay in sync without any change.
"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src, out = sys.argv[1:3]
PITCH = float(sys.argv[3]) if len(sys.argv) > 3 else 0.944  # 1.0 keeps the voice's natural pitch
SR = 48000
tl = json.load(open(os.path.join(HERE, "audio/timeline.json"), encoding="utf8"))

BASE = ("rubberband=tempo={tempo:.4f}:pitch={pitch}:formant=preserved:transients=smooth,"  # default ~1 semitone deeper
        "highpass=f=60,equalizer=f=140:t=q:w=0.9:g=3.5,equalizer=f=420:t=q:w=1.2:g=-1.5,"
        "equalizer=f=3200:t=q:w=1.4:g=1.5,deesser=i=0.35")
STYLE = {
    1: "acompressor=threshold=0.12:ratio=2.5:attack=15:release=200,volume=1.0",          # calm storytelling
    2: "acompressor=threshold=0.08:ratio=3.5:attack=8:release=150,volume=1.25",          # powerful: Ram Setu
    3: "lowpass=f=9000,acompressor=threshold=0.12:ratio=2:attack=20:release=250,volume=0.85",  # gentle: squirrel
    4: "lowpass=f=9000,acompressor=threshold=0.12:ratio=2:attack=20:release=250,volume=0.88",
    5: "acompressor=threshold=0.1:ratio=2.5:attack=15:release=250,aecho=0.85:0.8:55|95:0.16|0.10,volume=1.05",  # divine
    6: "acompressor=threshold=0.1:ratio=2.5:attack=15:release=250,aecho=0.85:0.8:55|95:0.12|0.08,volume=1.1",
}


def length(p):
    return sf.info(p).duration


track = np.zeros(int(tl["total"] * SR) + SR, dtype=np.float32)
with tempfile.TemporaryDirectory() as tmp:
    cues = tl["cues"]
    for k, c in enumerate(cues):
        i, target = c["i"], c["end"] - c["start"]
        # room before the next sentence (keep a 0.15 s breath); the caption itself stays up until end + 0.3 s
        room = (cues[k + 1]["start"] if k + 1 < len(cues) else tl["total"]) - c["start"] - 0.15
        # trim the model's leading/trailing silence (up to 0.8 s) so speech starts with its caption
        x, xsr = sf.read(os.path.join(src, f"{i:02d}.wav"), dtype="float32")
        loud = np.nonzero(np.abs(x) > 0.09 * np.abs(x).max())[0]
        pad = int(0.06 * xsr)
        x = x[max(0, loud[0] - pad):loud[-1] + pad]
        wav = os.path.join(tmp, f"trim{i:02d}.wav")
        sf.write(wav, x, xsr)
        raw = length(wav)
        tempo = min(1.12, max(0.85, raw / target))  # natural speed range only
        if raw / tempo > room:
            tempo = raw / room
        af = BASE.format(tempo=tempo, pitch=PITCH) + "," + STYLE[c["scene"]] + f",aresample={SR}"
        o = os.path.join(tmp, f"{i:02d}.wav")
        subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-i", wav, "-af", af, "-ac", "1", o])
        a, sr = sf.read(o, dtype="float32")
        a = a[: int(room * SR)]
        fade = min(len(a), int(0.03 * SR))
        a[-fade:] *= np.linspace(1, 0, fade)
        got = len(a) / SR
        lead = min(0.2, max(0.0, (target - got) / 2))  # a shorter line sits slightly inside its caption
        s = int((c["start"] + lead) * SR)
        track[s:s + len(a)] += a
        over = c["start"] + lead + got - (c["end"] + 0.3)
        flag = f"  !! voice ends {over:.2f}s after caption" if over > 0 else ""
        print(f"{i:02d} scene {c['scene']}  {raw:5.2f}s -> {got:5.2f}s (slot {target:5.2f})  tempo {tempo:.2f}{flag}",
              flush=True)
track = track[: int(tl["total"] * SR)]
track *= 0.89 / max(1e-6, np.abs(track).max())
sf.write(out, track, SR)
print("wrote", out, round(len(track) / SR, 2), "s")
