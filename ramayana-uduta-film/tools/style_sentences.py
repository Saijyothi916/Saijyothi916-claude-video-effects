"""Prepare per-sentence narration for build_audio.py: trim silence, set pace, EQ and per-scene delivery, 48 kHz.

usage: python style_sentences.py <narration.txt> <in_dir> <out_dir> [tempo]
tempo 0.90 matches the user's own speaking rate measured from the voice reference (~5.6 vs 6.2 syllables/s).
"""
import os
import subprocess
import sys
import tempfile

import numpy as np
import soundfile as sf

narr, src, out = sys.argv[1:4]
tempo = float(sys.argv[4]) if len(sys.argv) > 4 else 0.90
os.makedirs(out, exist_ok=True)
scenes = [int(l.split("|", 1)[0]) for l in open(narr, encoding="utf8").read().strip().split("\n")]
n_sc = max(scenes)
BASE = ("rubberband=tempo={t}:formant=preserved:transients=smooth,highpass=f=60,"
        "equalizer=f=140:t=q:w=0.9:g=3,equalizer=f=420:t=q:w=1.2:g=-1.5,equalizer=f=3200:t=q:w=1.4:g=1.5,"
        "deesser=i=0.35")
CALM = "acompressor=threshold=0.12:ratio=2.5:attack=15:release=200"
POWER = "acompressor=threshold=0.08:ratio=3.5:attack=8:release=150,volume=1.25"
GENTLE = "lowpass=f=9000,acompressor=threshold=0.12:ratio=2:attack=20:release=250,volume=0.86"
DIVINE = "acompressor=threshold=0.1:ratio=2.5:attack=15:release=250,aecho=0.85:0.8:55|95:0.14|0.09,volume=1.05"


def style(sc):
    if sc == 1:
        return CALM
    if sc == 2:
        return POWER  # Ram Setu construction
    if sc >= n_sc - 1:
        return DIVINE  # Rama's blessing and the message
    return GENTLE  # the squirrel scenes


with tempfile.TemporaryDirectory() as tmp:
    for i, sc in enumerate(scenes):
        x, sr = sf.read(os.path.join(src, f"{i:02d}.wav"), dtype="float32")
        loud = np.nonzero(np.abs(x) > 0.09 * np.abs(x).max())[0]
        pad = int(0.06 * sr)
        x = x[max(0, loud[0] - pad):loud[-1] + pad]
        t = os.path.join(tmp, "t.wav")
        sf.write(t, x, sr)
        af = BASE.format(t=tempo) + "," + style(sc) + ",aresample=48000"
        subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-i", t, "-af", af, "-ac", "1", "-ar", "48000",
                               os.path.join(out, f"{i:02d}.wav")])
    print("styled", len(scenes), "sentences")
