"""Assemble the finished film: animated still-image shots + the AI clip, captions, male narration, music, SFX.

usage: python assemble_final.py
Inputs (all must exist): build/shots/*.mp4 (animate_scenes.py), clips/clip10_blessing_bluehand.mp4,
audio/voiceover_telugu_male.wav, audio/music_bed.wav, audio/sfx_bed.wav, audio/captions.ass.
Output: chinna_uduta_goppa_bhakti.mp4 (1920x1080, 30 fps, H.264 + AAC) and audio/final_mix_male.wav.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE)
sys.path.insert(0, "tools")
from animate_scenes import OVERLAP, SHOTS, TOTAL  # noqa: E402

XF = OVERLAP
CLIP = "clips/clip10_blessing_bluehand.mp4"
CLIP_T0, CLIP_T1 = 100.44, 121.23  # scene 5 window on the narration timeline


def run(cmd):
    print(" ".join(cmd[:6]), "...", flush=True)
    subprocess.check_call(cmd)


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", p]).strip())


# 1) the AI clip, slowed to fill its window (motion-interpolated), upscaled and graded like the rest
os.makedirs("build", exist_ok=True)
need = (CLIP_T1 - CLIP_T0) + XF
speed = dur(CLIP) / (need + 0.4)  # margin: interpolation drops the last frames
clip_seg = "build/seg_clip10.mp4"
if not os.path.exists(clip_seg):
    run(["ffmpeg", "-v", "error", "-y", "-i", CLIP, "-an", "-vf",
         f"setpts=PTS/{speed:.5f},minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1,"
         "scale=1920:1097:flags=lanczos,crop=1920:1080,eq=saturation=1.05:contrast=1.03,format=yuv420p",
         "-t", f"{need:.3f}", "-c:v", "libx264", "-crf", "16", "-preset", "medium", clip_seg])

# 2) timeline of segments (start, file, length)
segs = []
for s in SHOTS:
    segs.append((s["t0"], f"build/shots/{s['id']}.mp4"))
segs.append((CLIP_T0, clip_seg))
segs.sort()
for i, (t0, p) in enumerate(segs):
    nxt = segs[i + 1][0] if i + 1 < len(segs) else TOTAL
    have = dur(p)
    want = (nxt - t0) + (XF if i + 1 < len(segs) else 0)
    assert have >= want - 0.05, f"{p} is {have:.2f}s, needs {want:.2f}s"
    kind = "AI VIDEO" if p == clip_seg else "image animation"
    print(f"{t0:7.2f}-{nxt:7.2f}  {kind:16s} {p}")

# 3) audio mix: male voice on top; music ducked under the voice; SFX lightly ducked; the clip's own ambience
run(["ffmpeg", "-v", "error", "-y",
     "-i", "audio/voiceover_telugu_male.wav", "-i", "audio/music_bed.wav", "-i", "audio/sfx_bed.wav", "-i", CLIP,
     "-filter_complex",
     "[0:a]aformat=channel_layouts=stereo,asplit=3[v][sc1][sc2];"
     "[1:a]aformat=channel_layouts=stereo,volume=0.50[m];"
     "[m][sc1]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=600[md];"
     "[2:a]aformat=channel_layouts=stereo,volume=0.85[fx];"
     "[fx][sc2]sidechaincompress=threshold=0.05:ratio=2.5:attack=60:release=700[fxd];"
     f"[3:a]atempo={speed:.5f},aformat=channel_layouts=stereo,volume=0.35,"
     f"afade=t=in:d=1.2,afade=t=out:st={CLIP_T1 - CLIP_T0 - 1.0:.2f}:d=1.6,"
     f"adelay={int(CLIP_T0 * 1000)}|{int(CLIP_T0 * 1000)},apad[amb];"
     "[v][md][fxd][amb]amix=inputs=4:normalize=0:duration=first,"
     "loudnorm=I=-15:TP=-1.5:LRA=11[out]",
     "-map", "[out]", "-ar", "48000", "-ac", "2", "audio/final_mix_male.wav"])

OUT = "chinna_uduta_goppa_bhakti.mp4"
if "--audio-only" in sys.argv and os.path.exists(OUT):
    # picture unchanged: swap in the new mix without re-encoding the video
    run(["ffmpeg", "-v", "error", "-y", "-i", OUT, "-i", "audio/final_mix_male.wav", "-map", "0:v", "-map", "1:a",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-t", f"{TOTAL:.3f}", "-movflags", "+faststart",
         "build/remux.mp4"])
    os.replace("build/remux.mp4", OUT)
    print("wrote", OUT, "(audio only)", round(dur(OUT), 2), "s")
    sys.exit(0)

# 4) picture: dissolve chain, captions, fades, mux
inputs, chain = [], []
for _, p in segs:
    inputs += ["-i", p]
prep = [f"[{i}:v]fps=30,settb=AVTB,format=yuv420p[s{i}]" for i in range(len(segs))]
prev = "s0"
for i in range(1, len(segs)):
    off = segs[i][0]  # the next shot starts fading in exactly at its narration time
    chain.append(f"[{prev}][s{i}]xfade=transition=fade:duration={XF}:offset={off:.3f}[x{i}]")
    prev = f"x{i}"
chain.append(f"[{prev}]ass=audio/captions.ass:fontsdir=fonts:shaping=complex,"
             f"fade=t=in:st=0:d=1.2,fade=t=out:st={TOTAL - 2.2:.2f}:d=2.2,format=yuv420p[v]")
na = len(segs)
run(["ffmpeg", "-v", "error", "-y", *inputs, "-i", "audio/final_mix_male.wav",
     "-filter_complex", ";".join(prep + chain), "-map", "[v]", "-map", f"{na}:a", "-t", f"{TOTAL:.3f}",
     "-r", "30", "-c:v", "libx264", "-profile:v", "high", "-crf", "18", "-preset", "slow", "-pix_fmt", "yuv420p",
     "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "chinna_uduta_goppa_bhakti.mp4"])
print("wrote chinna_uduta_goppa_bhakti.mp4", round(dur("chinna_uduta_goppa_bhakti.mp4"), 2), "s")
