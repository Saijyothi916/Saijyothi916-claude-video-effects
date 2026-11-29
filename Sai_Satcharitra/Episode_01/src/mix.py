"""Mix voiceover + score with voice-keyed ducking, fades, and loudness normalisation.
Output: Music/mix_premaster.wav, then Final/mix.wav (-14 LUFS integrated, -1.5 dBTP) via ffmpeg loudnorm.
"""
import json, subprocess
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
from scipy.ndimage import uniform_filter1d

EP = Path(__file__).resolve().parents[1]
CFG = json.loads((EP / "episode.json").read_text())
SR = 48000
N = int(SR * CFG["video"]["duration"])
db = lambda x: 10 ** (x / 20)

def load(p):
    x, sr = sf.read(p, dtype="float32", always_2d=True)
    x = x.T
    if sr != SR: x = resample_poly(x, SR, sr, axis=1)
    if x.shape[0] == 1: x = np.repeat(x, 2, 0)
    out = np.zeros((2, N), np.float32); out[:, : min(N, x.shape[1])] = x[:, :N]
    return out

def main():
    vo = load(EP / "Voiceover/voiceover.wav")
    st = {k: load(EP / f"Music/{k}.wav") for k in ["tanpura", "flute", "bells", "ambience"]}
    # voice activity envelope (smoothed) for ducking
    env = uniform_filter1d(np.abs(vo[0]), int(0.05 * SR))
    act = (env > 0.02).astype(np.float32)
    act = uniform_filter1d(act, int(0.6 * SR))  # 0.6 s smooth attack/release
    act = np.clip(act * 2.0, 0, 1)
    duck = 1 - act * (1 - db(-7))           # music dips 7 dB while she speaks
    levels = {"tanpura": -16, "flute": -12, "bells": -11, "ambience": -23}
    bed = sum(st[k] * db(levels[k]) for k in st)
    bed[:, :] *= duck
    t = np.arange(N) / SR
    fade = np.clip(t / 2.0, 0, 1) * np.clip((CFG["video"]["duration"] - t) / 3.0, 0, 1)
    bed *= fade
    mix = vo * db(-1.0) * np.clip((CFG["video"]["duration"] - t) / 0.5, 0, 1) + bed
    sf.write(EP / "Music/mix_premaster.wav", mix.T, SR, subtype="PCM_24")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(EP / "Music/mix_premaster.wav"),
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=9", "-ar", "48000", "-c:a", "pcm_s24le",
                    str(EP / "Final/mix.wav")], check=True)
    print("peak premaster dBFS:", round(20 * np.log10(np.abs(mix).max()), 2))

if __name__ == "__main__":
    main()
