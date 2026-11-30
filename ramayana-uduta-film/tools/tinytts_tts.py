"""Telugu narration with Indic Tiny TTS (sulabhkatiyar/indic-tiny-tts-telugu, CC-BY-4.0), male voice.

usage: python tinytts_tts.py <model_dir> <narration.txt> <out_dir>
One wav per sentence (NN.wav); "…" becomes a 0.45 s pause, as with the SYSPIN script.
"""
import os
import re
import sys

import numpy as np
import soundfile as sf

model_dir, narration, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
sys.path.insert(0, model_dir)
from indic_tiny_tts import TinyTTS  # noqa: E402

tts = TinyTTS.from_pretrained(model_dir, device="cpu")
sr = getattr(tts, "sample_rate", None) or 24000
lines = [l.split("|", 1)[1] for l in open(narration, encoding="utf8").read().strip().split("\n")]
for i, text in enumerate(lines):
    text = re.sub(r"[🙏'‘’]", "", text)
    parts = [p.strip() for p in text.split("…") if p.strip()]
    audio = []
    for j, p in enumerate(parts):
        w = tts.synthesize(p, voice="male")
        w = w.numpy() if hasattr(w, "numpy") else np.asarray(w)
        audio.append(w.squeeze().astype(np.float32))
        if j < len(parts) - 1:
            audio.append(np.zeros(int(sr * 0.45), np.float32))
    wav = np.concatenate(audio)
    sf.write(os.path.join(out, f"{i:02d}.wav"), wav, sr)
    print(i, round(len(wav) / sr, 2), flush=True)
print("sample rate", sr)
