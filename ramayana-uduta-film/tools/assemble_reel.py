"""Assemble the 1-minute vertical reel (1080x1920, 30 fps, H.264 + AAC).

usage: python assemble_reel.py [--allow-missing]
Inputs: colab/reel_pack/shots.json, clips_reel/<shot>_seg1.mp4 (portrait AI clips),
clips/clip10_blessing_bluehand.mp4 (existing AI clip, cut into portrait framings), audio_reel/*.
Output: chinna_uduta_reel_9x16.mp4
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE)
XF = 0.45
PACK = os.environ.get("REEL_PACK", "colab/reel_pack")      # v2: colab/reel_pack_v2
AUD = os.environ.get("REEL_AUDIO", "audio_reel")            # v2: audio_reel_v2
SH = json.load(open(f"{PACK}/shots.json", encoding="utf8"))
TOTAL = SH["total_seconds"]
OUTV = os.environ.get("REEL_OUT", "chinna_uduta_reel_9x16.mp4")
B = "build/" + os.path.basename(PACK)
os.makedirs(B, exist_ok=True)
FIT = ("fps=30,scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,"
       "unsharp=5:5:0.6:5:5:0.0,eq=saturation=1.05:contrast=1.03,format=yuv420p")
# the existing landscape blessing clip (1344x768): (start, end, centre-x of the portrait crop) per camera shot
BLESSING_CUTS = [(2.5, 4.75, 0.57), (4.75, 10.875, 0.42), (10.875, 12.6, 0.57)]


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                          "csv=p=0", p]).strip())


def run(cmd):
    subprocess.check_call(cmd)


def fit(src, need, out, extra=""):
    have = dur(src)
    speed = min(1.3, max(0.7, have / (need + 0.2)))
    vf = f"setpts=PTS/{speed:.5f}"
    if speed < 0.97:
        vf += ",minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1"
    run(["ffmpeg", "-v", "error", "-y", "-i", src, "-an", "-vf", (extra + "," if extra else "") + vf + "," + FIT,
         "-t", f"{need:.3f}", "-c:v", "libx264", "-crf", "16", "-preset", "medium", out])
    got = dur(out)
    if got < need - 0.05:
        pad = out.replace(".mp4", "_pad.mp4")
        run(["ffmpeg", "-v", "error", "-y", "-i", out, "-vf",
             f"tpad=stop_mode=clone:stop_duration={need - got + 0.1:.3f}", "-t", f"{need:.3f}",
             "-c:v", "libx264", "-crf", "16", "-preset", "medium", pad])
        os.replace(pad, out)
    return speed


segs, shots = [], SH["shots"]
for i, s in enumerate(shots):
    need = (s["t1"] - s["t0"]) + (XF if i + 1 < len(shots) else 0)
    out = f"{B}/seg_{i:02d}.mp4"
    if "existing" in s:
        parts = []
        for k, (a, b, cx) in enumerate(BLESSING_CUTS):
            p = f"{B}/bless_{k}.mp4"
            cw = 768 * 1080 / 1920
            x = int(min(max(0, cx * 1344 - cw / 2), 1344 - cw))
            run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-to", str(b), "-i", s["existing"], "-an", "-vf",
                 f"crop={int(cw)}:768:{x}:0", "-c:v", "libx264", "-crf", "14", "-preset", "fast", p])
            parts.append(p)
        with open(f"{B}/bless.txt", "w") as f:
            f.writelines(f"file '{os.path.abspath(p)}'\n" for p in parts)
        run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{B}/bless.txt", "-c", "copy",
             f"{B}/bless_all.mp4"])
        sp = fit(f"{B}/bless_all.mp4", need, out)
        kind = f"AI video (existing blessing clip, portrait cuts, {sp:.2f}x)"
    else:
        src = f"clips_reel/{s['id']}_seg1.mp4"
        pref = os.environ.get("REEL_PREFER")  # e.g. clips_reel_retry: use a better take when one exists
        if pref and os.path.exists(f"{pref}/{s['id']}_seg1.mp4"):
            src = f"{pref}/{s['id']}_seg1.mp4"
        if not os.path.exists(src):
            if "--allow-missing" not in sys.argv:
                sys.exit(f"missing {src}")
            img = f"{PACK}/{s['start_image']}" if (s.get("start_image") or "").startswith("start") else None
            if img is None:
                run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=1080x1920:r=30", "-t",
                     f"{need:.3f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", out])
            else:
                run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", img, "-t", f"{need:.3f}", "-vf", FIT,
                     "-c:v", "libx264", "-crf", "18", "-preset", "fast", out])
            kind = "MISSING (placeholder)"
        else:
            sp = fit(src, need, out)
            kind = f"AI video ({sp:.2f}x)" + (" [retry take]" if "retry" in src else "")
    segs.append((s["t0"], out))
    print(f"{s['t0']:6.2f}-{s['t1']:6.2f}  {kind:48s} {s['id']}", flush=True)

bl = next(s for s in shots if "existing" in s)
bdur = sum(b - a for a, b, _ in BLESSING_CUTS)
aspeed = bdur / ((bl["t1"] - bl["t0"]) + XF + 0.2)
run(["ffmpeg", "-v", "error", "-y", "-i", f"{AUD}/voiceover_telugu.wav", "-i", f"{AUD}/music_bed.wav",
     "-i", f"{AUD}/sfx_reel.wav", "-ss", str(BLESSING_CUTS[0][0]), "-to", str(BLESSING_CUTS[-1][1]),
     "-i", bl["existing"], "-filter_complex",
     "[0:a]aformat=channel_layouts=stereo,asplit=3[v][sc1][sc2];"
     "[1:a]aformat=channel_layouts=stereo,volume=0.50[m];[m][sc1]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=600[md];"
     "[2:a]aformat=channel_layouts=stereo,volume=0.85[fx];[fx][sc2]sidechaincompress=threshold=0.05:ratio=2.5:attack=60:release=700[fxd];"
     f"[3:a]atempo={min(2.0, max(0.5, aspeed)):.5f},aformat=channel_layouts=stereo,volume=0.35,afade=t=in:d=0.6,"
     f"afade=t=out:st={bl['t1'] - bl['t0'] - 0.6:.2f}:d=0.8,adelay={int(bl['t0'] * 1000)}|{int(bl['t0'] * 1000)},apad[amb];"
     "[v][md][fxd][amb]amix=inputs=4:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[out]",
     "-map", "[out]", "-ar", "48000", "-ac", "2", f"{AUD}/final_mix_reel.wav"])

inputs = []
for _, p in segs:
    inputs += ["-i", p]
prep = [f"[{i}:v]fps=30,settb=AVTB,format=yuv420p[s{i}]" for i in range(len(segs))]
chain, prev = [], "s0"
for i in range(1, len(segs)):
    chain.append(f"[{prev}][s{i}]xfade=transition=fade:duration={XF}:offset={segs[i][0]:.3f}[x{i}]")
    prev = f"x{i}"
chain.append(f"[{prev}]ass={AUD}/captions.ass:fontsdir=fonts:shaping=complex,"
             f"fade=t=in:st=0:d=0.5,fade=t=out:st={TOTAL - 1.2:.2f}:d=1.2,format=yuv420p[v]")
run(["ffmpeg", "-v", "error", "-y", *inputs, "-i", f"{AUD}/final_mix_reel.wav", "-filter_complex",
     ";".join(prep + chain), "-map", "[v]", "-map", f"{len(segs)}:a", "-t", f"{TOTAL:.3f}", "-r", "30",
     "-c:v", "libx264", "-profile:v", "high", "-crf", "18", "-preset", "slow", "-pix_fmt", "yuv420p",
     "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", OUTV])
print("wrote", OUTV, round(dur(OUTV), 2), "s")
