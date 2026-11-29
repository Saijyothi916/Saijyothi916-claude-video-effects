"""Female devotional voiceover for Episode 01 using Kokoro-82M (ONNX, Apache-2.0), run locally on CPU.

The script text is NEVER altered. Only the phonemes of a few Indian words are corrected
so they are pronounced properly (Shirdi, Satcharitra, Shraddha, Saburi, Shri, Om, Ram).

Output: Voiceover/voiceover.wav (24 kHz mono) + Voiceover/timings.json (per-line start/end).
"""
import json, re, sys
from pathlib import Path
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

EP = Path(__file__).resolve().parents[1]
CFG = json.loads((EP / "episode.json").read_text())
KDIR = Path(CFG["tts"]["model_dir"]).expanduser()

# phoneme corrections (espeak en-us output -> natural Indian pronunciation)
FIX = [
    ("ʃˈɪədi", "ʃˈɪɹdi"),            # Shirdi  -> SHIR-dee
    ("sˈætʃɐɹˌɪtɹə", "sʌtʃəɹˈɪtɹə"),  # Satcharitra -> sut-cha-RIT-ra
    ("ʃɹˈædə", "ʃɹˈʌddɑː"),           # Shraddha -> SHRUD-dhaa
    ("sˈæbɛɹi", "sʌbˈuːɹi"),          # Saburi -> sa-BOO-ri
    ("ʃɹˈaɪ", "ʃɹˈiː"),               # Shri -> shree
    ("ˈɑːm sˈaɪ ɹˈæm", "ˈoʊm sˈaɪ ɹˈɑːm"),  # Om Sai Ram
    ("bˈɑːbə", "bˈɑːbɑː"),            # Baba
]

def main():
    t = CFG["tts"]
    k = Kokoro(str(KDIR / "onnx/model.onnx"), str(KDIR / "voices.npz"))
    voices = np.load(KDIR / "voices.npz")
    style = sum(w * voices[v] for v, w in t["voice_blend"].items())
    sr = 24000
    lead = np.zeros(int(t["lead_in"] * sr), np.float32)
    out, timings, cur = [lead], [], t["lead_in"]
    for i, line in enumerate(CFG["narration"]):
        ph = k.tokenizer.phonemize(line["text"], "en-us")
        for a, b in FIX:
            ph = ph.replace(a, b)
        audio, _ = k.create(ph, voice=style, speed=t["speed"], is_phonemes=True)
        audio = audio.astype(np.float32)
        # trim leading/trailing near-silence so pauses are exactly what we choose
        nz = np.where(np.abs(audio) > 0.01)[0]
        audio = audio[max(nz[0] - 2400, 0): nz[-1] + 2400]
        f = min(len(audio), 960); audio[-f:] *= np.linspace(1, 0, f)  # 40 ms fade-out
        dur = len(audio) / sr
        timings.append({"i": i, "text": line["text"], "start": round(cur, 3), "end": round(cur + dur, 3), "phonemes": ph})
        out += [audio, np.zeros(int(line["pause"] * sr), np.float32)]
        cur += dur + line["pause"]
        print(f"{i:2d} {timings[-1]['start']:6.2f}-{timings[-1]['end']:6.2f}  {line['text']}")
    wav = np.concatenate(out)
    wav = wav / (np.abs(wav).max() + 1e-9) * 0.89  # peak -1 dBFS
    vo = EP / "Voiceover"
    sf.write(vo / "voiceover.wav", wav, sr, subtype="PCM_16")
    (vo / "timings.json").write_text(json.dumps(timings, indent=1, ensure_ascii=False))
    print("total", round(len(wav) / sr, 2), "s")

if __name__ == "__main__":
    main()
