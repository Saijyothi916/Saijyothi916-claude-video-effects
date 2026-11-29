"""Word-level alignment of the voiceover to the EXACT script (local Whisper, faster-whisper).

Also performs QC: prints any script words Whisper did not hear identically.
Output: Voiceover/words.json  [{word, start, end}] in script order (script spelling).
"""
import json, re, difflib
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
from faster_whisper import WhisperModel

EP = Path(__file__).resolve().parents[1]
CFG = json.loads((EP / "episode.json").read_text())
norm = lambda w: re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))

def main():
    a, sr = sf.read(EP / "Voiceover/voiceover.wav", dtype="float32")
    a16 = resample_poly(a, 16000, sr).astype(np.float32)
    m = WhisperModel("small.en", device="cpu", compute_type="int8")
    segs, _ = m.transcribe(a16, beam_size=5, word_timestamps=True,
                           initial_prompt="Shirdi, Shri Sai Baba, Sai Satcharitra, Shraddha, Saburi, Om Sai Ram.")
    heard = [w for s in segs for w in s.words]
    script = [w for line in CFG["narration"] for w in line["text"].split()]
    A, B = [norm(w) for w in script], [norm(w.word) for w in heard]
    sm = difflib.SequenceMatcher(None, A, B, autojunk=False)
    times = [None] * len(script)
    mism = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1):
            for k in range(i2 - i1):
                times[i1 + k] = (heard[j1 + k].start, heard[j1 + k].end)
        if tag != "equal":
            mism.append((" ".join(script[i1:i2]), " ".join(w.word for w in heard[j1:j2])))
    # interpolate any unmatched words
    for i, t in enumerate(times):
        if t is None:
            p = next((times[j][1] for j in range(i - 1, -1, -1) if times[j]), 0.0)
            n = next((times[j][0] for j in range(i + 1, len(times)) if times[j]), p + 0.4)
            times[i] = (p, n)
    out = [{"word": w, "start": round(s, 3), "end": round(e, 3)} for w, (s, e) in zip(script, times)]
    (EP / "Voiceover/words.json").write_text(json.dumps(out, indent=0, ensure_ascii=False))
    print("Whisper heard:", " ".join(w.word.strip() for w in heard))
    print("QC differences (script -> heard):", mism if mism else "NONE")

if __name__ == "__main__":
    main()
