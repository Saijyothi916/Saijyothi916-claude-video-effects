"""Quality checks for the finished film.

usage: python qc.py [film.mp4]
1 format (1920x1080, 30 fps, H.264, AAC, ~2:33)   2 black frames   3 frozen stretches (every shot must move)
4 narration present in every one of the 28 caption slots   5 caption timing vs. the male voice
6 full decode (plays to the end)   7 contact sheets for the visual Rama / character check (build/qc_*.jpg)
"""
import json
import os
import re
import subprocess
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE)
film = sys.argv[1] if len(sys.argv) > 1 else "chinna_uduta_goppa_bhakti.mp4"
ok = True


def report(name, passed, detail=""):
    global ok
    ok &= passed
    print(f"[{'PASS' if passed else 'FAIL'}] {name}  {detail}")


# 1 format
pr = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", film]))
v = next(s for s in pr["streams"] if s["codec_type"] == "video")
a = next(s for s in pr["streams"] if s["codec_type"] == "audio")
d = float(pr["format"]["duration"])
fps = eval(v["avg_frame_rate"])
report("format", v["width"] == 1920 and v["height"] == 1080 and abs(fps - 30) < 0.01 and v["codec_name"] == "h264"
       and a["codec_name"] == "aac" and 150 <= d <= 160,
       f"{v['width']}x{v['height']} {fps:.2f}fps {v['codec_name']}/{a['codec_name']} {d:.2f}s")

# 2 black frames (ignore the deliberate 1.2 s fade-in and 2.2 s fade-out)
bl = subprocess.run(["ffmpeg", "-i", film, "-vf", "blackdetect=d=0.25:pix_th=0.08", "-an", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
spans = [(float(s), float(e)) for s, e in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", bl)]
bad = [(s, e) for s, e in spans if s > 1.3 and e < d - 2.3]
report("no black frames", not bad, f"black spans {spans} (fades allowed)")

# 3 frozen stretches
fr = subprocess.run(["ffmpeg", "-i", film, "-vf", "freezedetect=n=0.0008:d=1.5", "-an", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
frz = re.findall(r"freeze_start: ([\d.]+).*?freeze_duration: ([\d.]+)", fr, re.S)
report("every scene moves (no freeze >= 1.5 s)", not frz, f"freezes: {frz}")

# 4 + 5 narration and caption sync, using the male voice track
tl = json.load(open("audio/timeline.json", encoding="utf8"))
vo, sr = sf.read("audio/voiceover_telugu_male.wav")
vo = vo if vo.ndim == 1 else vo.mean(1)
hop = int(0.02 * sr)
rms = np.sqrt(np.convolve(vo ** 2, np.ones(hop) / hop, "same"))[::hop]
active = rms > 0.02
missing, drift = [], []
for c in tl["cues"]:
    s, e = int(c["start"] / 0.02), int((c["end"] + 0.3) / 0.02)
    seg = active[s:e]
    if seg.mean() < 0.3:
        missing.append(c["i"])
        continue
    on = c["start"] + np.argmax(seg) * 0.02
    off = c["start"] + (len(seg) - np.argmax(seg[::-1])) * 0.02
    # speech must start within 0.35 s of the caption and must not run past the caption by > 0.5 s
    nxt = next((x["start"] for x in tl["cues"] if x["i"] == c["i"] + 1), tl["total"])
    after = active[int((c["end"] + 0.3) / 0.02):int(nxt / 0.02)]
    spill = (np.argmin(after) * 0.02) if len(after) and after[0] else 0.0
    if on - c["start"] > 0.35 or spill > 0.5:
        drift.append((c["i"], round(on - c["start"], 2), round(spill, 2)))
report("narration complete (28 sentences)", not missing and len(tl["cues"]) == 28, f"silent slots: {missing}")
report("captions in sync with the voice", not drift, f"(cue, onset delay, spill past caption): {drift}")
fa, fsr = sf.read("audio/final_mix_male.wav")
report("final mix length", abs(len(fa) / fsr - tl["total"]) < 0.1, f"{len(fa) / fsr:.2f}s")

# 6 full decode
dec = subprocess.run(["ffmpeg", "-v", "error", "-i", film, "-f", "null", "-"], capture_output=True, text=True)
report("decodes cleanly to the end", dec.returncode == 0 and not dec.stderr.strip(), dec.stderr.strip()[:200])

# 7 contact sheets for the eye: every shot's middle frame, and dense sampling of the Rama shots
sys.path.insert(0, "tools")
from animate_scenes import SHOTS  # noqa: E402

mids = [((s["t0"] + s["t1"]) / 2, s["id"]) for s in SHOTS] + [(110.8, "clip10_ai_video")]
mids.sort()
sel = "+".join(f"between(t\\,{m - 0.02:.2f}\\,{m + 0.02:.2f})" for m, _ in mids)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", film, "-vf",
                f"select='{sel}',scale=384:-1,tile=4x6", "-frames:v", "1", "build/qc_all_shots.jpg"])
rama_t = [1, 4, 7, 101.5, 104, 106, 108, 110, 112, 114, 116, 118, 120, 123, 127, 140, 146, 151]
sel = "+".join(f"between(t\\,{m - 0.02:.2f}\\,{m + 0.02:.2f})" for m in rama_t)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", film, "-vf",
                f"select='{sel}',scale=480:-1,tile=3x6", "-frames:v", "1", "build/qc_rama.jpg"])
print("contact sheets: build/qc_all_shots.jpg, build/qc_rama.jpg")
print("ALL CHECKS PASSED" if ok else "SOME CHECKS FAILED")
