"""Assemble the final film from the 12 AI clips, timed to the narration.

usage: python assemble.py [--draft]
Expects clips/clip01_*.mp4 ... clips/clip12_*.mp4 (any length, 16:9, from Canva / Kling / Veo etc.),
audio/final_mix.wav, audio/captions.ass and audio/timeline.json (made by build_audio.py).
Each clip is stretched or trimmed to its window (speed kept between 0.7x and 1.25x, slow-motion via
motion interpolation), joined with 0.6 s dissolves, upscaled to 1920x1080, captioned and muxed.
"""
import glob
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE)
DRAFT = "--draft" in sys.argv
XF = 0.6  # dissolve length

tl = json.load(open("audio/timeline.json", encoding="utf8"))
total = tl["total"]
sc = {int(k): v for k, v in tl["scenes"].items()}
# scene boundaries sit halfway through the pause between scenes
bounds = {1: 0.0}
for k in range(2, 7):
    bounds[k] = (sc[k - 1][1] + sc[k][0]) / 2
bounds[7] = total
SHOTS_PER_SCENE = {1: [1, 2], 2: [3, 4], 3: [5, 6, 7], 4: [8, 9], 5: [10], 6: [11, 12]}

windows = {}
for s, shots in SHOTS_PER_SCENE.items():
    a, b = bounds[s], bounds[s + 1]
    step = (b - a) / len(shots)
    for j, n in enumerate(shots):
        windows[n] = (a + j * step, a + (j + 1) * step)

files = {}
for n in range(1, 13):
    hit = sorted(glob.glob(f"clips/clip{n:02d}_*.mp4"))
    if not hit:
        sys.exit(f"missing clip {n:02d} (clips/clip{n:02d}_<name>.mp4)")
    files[n] = hit[0]


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", p]).strip())


os.makedirs("build", exist_ok=True)
segs = []
for n in range(1, 13):
    a, b = windows[n]
    need = (b - a) + (XF if n < 12 else 0)  # overlap for the dissolve
    have = dur(files[n])
    speed = min(1.25, max(0.7, have / need))
    vf = f"setpts=PTS/{speed:.4f}"
    if speed < 0.97 and not DRAFT:
        vf += ",minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1"
    vf += (",fps=30,scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,"
           "eq=saturation=1.06:contrast=1.03,format=yuv420p")
    out = f"build/seg{n:02d}.mp4"
    subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-i", files[n], "-an", "-vf", vf,
                           "-t", f"{need:.3f}", "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", out])
    segs.append((out, need))
    print(f"clip {n:02d}: {a:6.2f}-{b:6.2f}s  speed {speed:.2f}x", flush=True)

# dissolve chain
inputs, chain, prev, t = [], [], "0:v", segs[0][1]
for i, (p, d) in enumerate(segs):
    inputs += ["-i", p]
for i in range(1, len(segs)):
    off = t - XF
    lab = f"x{i}"
    chain.append(f"[{prev}][{i}:v]xfade=transition=fade:duration={XF}:offset={off:.3f}[{lab}]")
    prev, t = lab, off + segs[i][1]
na = len(segs)
chain.append(f"[{prev}]ass=audio/captions.ass:fontsdir=fonts:shaping=complex,"
             f"fade=t=in:st=0:d=1.2,fade=t=out:st={total - 2.0:.2f}:d=2.0,format=yuv420p[v]")
name = "chinna_uduta_goppa_bhakti_DRAFT.mp4" if DRAFT else "chinna_uduta_goppa_bhakti.mp4"
cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-i", "audio/final_mix.wav",
       "-filter_complex", ";".join(chain), "-map", "[v]", "-map", f"{na}:a", "-t", f"{total:.3f}",
       "-c:v", "libx264", "-crf", "18", "-preset", "slow" if not DRAFT else "veryfast",
       "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", name]
subprocess.check_call(cmd)
print("wrote", name, f"({dur(name):.2f}s)")
