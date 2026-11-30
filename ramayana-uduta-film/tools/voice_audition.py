"""Make short audition samples of every free male Telugu voice, from the same 4 lines of the script.

usage: python voice_audition.py <models_dir> <out_dir>
models_dir holds: syspin_male/ (SYSPIN TeluguMale), tinytts/ (indic-tiny-tts-telugu), piper/ (te_IN-venkatesh-medium).
Every sample gets the same light processing (gentle slowdown, EQ, loudness) so the voices compare fairly.
"""
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
import soundfile as sf

models, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lines = [l.split("|", 1)[1] for l in open(os.path.join(HERE, "narration.txt"), encoding="utf8").read().strip().split("\n")]
PICK = [3, 10, 18, 26]  # Ram Setu (powerful), squirrel in the water (gentle), blessing (majestic), the message
texts = [re.sub(r"[🙏'‘’]", "", lines[i]).strip() for i in PICK]


def parts(t):
    return [p.strip() for p in t.split("…") if p.strip()]


def syspin(t):
    sys.path.insert(0, os.path.join(models, "syspin_male"))
    import torch
    from extra import CharactersConfig, TTSTokenizer, VitsCharacters, VitsConfig
    d = os.path.join(models, "syspin_male")
    letters = open(os.path.join(d, "chars.txt"), encoding="utf8").read().strip("\n")
    cfg = VitsConfig(text_cleaner="multilingual_cleaners", characters=CharactersConfig(
        characters_class=VitsCharacters, pad="<PAD>", eos="<EOS>", bos="<BOS>", blank="<BLNK>",
        characters=letters, punctuations="!¡'(),-.:;¿? ", phonemes=None))
    tok, _ = TTSTokenizer.init_from_config(cfg)
    net = syspin.net = getattr(syspin, "net", None) or torch.jit.load(os.path.join(d, "te_male_vits_30hrs.pt"))
    with torch.no_grad():
        return net(torch.tensor([tok.text_to_ids(t)])).squeeze().numpy(), 22050


def tiny(t):
    sys.path.insert(0, os.path.join(models, "tinytts"))
    from indic_tiny_tts import TinyTTS
    m = tiny.m = getattr(tiny, "m", None) or TinyTTS.from_pretrained(os.path.join(models, "tinytts"), device="cpu")
    w = m.synthesize(t, voice="male")
    w = w.numpy() if hasattr(w, "numpy") else np.asarray(w)
    return w.squeeze().astype(np.float32), getattr(m, "sample_rate", 24000)


def piper_v(t):
    from piper import PiperVoice
    v = piper_v.v = getattr(piper_v, "v", None) or PiperVoice.load(os.path.join(models, "piper",
                                                                                "te_IN-venkatesh-medium.onnx"))
    chunks = [c.audio_float_array for c in v.synthesize(t)]
    return np.concatenate(chunks).astype(np.float32), v.config.sample_rate


VOICES = {"A_syspin_male": syspin, "C_tiny_tts_male": tiny, "D_piper_venkatesh": piper_v}
if len(sys.argv) > 3:  # optional: only these voices, e.g. A_syspin_male,D_piper_venkatesh
    VOICES = {k: v for k, v in VOICES.items() if k in sys.argv[3].split(",")}
POST = {  # same light treatment for all; B is SYSPIN made deeper
    "A_syspin_male": "atempo=0.92,equalizer=f=140:t=q:w=0.9:g=3",
    "B_syspin_male_deep": "rubberband=pitch=0.84:formant=preserved,atempo=0.92,equalizer=f=120:t=q:w=0.9:g=4",
    "C_tiny_tts_male": "atempo=0.92,equalizer=f=140:t=q:w=0.9:g=3",
    "D_piper_venkatesh": "atempo=0.92,equalizer=f=140:t=q:w=0.9:g=3",
}

with tempfile.TemporaryDirectory() as tmp:
    for name, fn in VOICES.items():
        sr_out, pieces = 48000, []
        for t in texts:
            for j, p in enumerate(parts(t)):
                w, sr = fn(p)
                w = w / (np.abs(w).max() + 1e-6) * 0.9
                pieces.append((w, sr))
                pieces.append((np.zeros(int(sr * (0.45 if j < len(parts(t)) - 1 else 1.1)), np.float32), sr))
        raw = os.path.join(tmp, name + ".wav")
        sr0 = pieces[0][1]
        sf.write(raw, np.concatenate([p for p, s in pieces]), sr0)
        variants = [name] + (["B_syspin_male_deep"] if name == "A_syspin_male" else [])
        for vname in variants:
            dst = os.path.join(out, vname + ".mp3")
            subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af",
                                   POST[vname] + ",loudnorm=I=-16:TP=-1.5,aresample=48000", "-ac", "1",
                                   "-c:a", "libmp3lame", "-b:a", "192k", dst])
            print("wrote", dst, flush=True)
