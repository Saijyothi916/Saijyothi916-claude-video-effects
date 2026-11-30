"""Assemble the v3 film: AI-generated clips + the existing blessing clip, narration in the user's voice, captions.

usage: python assemble_v3.py [--allow-missing]
Inputs: colab/colab_pack/shots.json, clips_ai/<shot>_seg<N>.mp4, clips/clip10_blessing_bluehand.mp4,
audio_v3/{voiceover_telugu_myvoice.wav, music_bed.wav, captions.ass}, audio_v3/sfx_v3.wav (build_sfx_v3.py).
Output: chinna_uduta_goppa_bhakti_v3.mp4 (1920x1080, 30 fps, H.264 + AAC).
--allow-missing fills a missing shot with a held start frame (marked in the log), for previews only.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE)
XF = 0.6
PACK = "colab/colab_pack"
SH = json.load(open(f"{PACK}/shots.json", encoding="utf8"))
TOTAL = SH["total_seconds"]
OUTV = "chinna_uduta_goppa_bhakti_v3.mp4"
os.makedirs("build/v3", exist_ok=True)
by_id = {s["id"]: s for s in SH["shots"]}


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                          "csv=p=0", p]).strip())


def run(cmd):
    subprocess.check_call(cmd)


def source_for(s):
    """Concatenate a shot's generated segments into one source clip; returns (path, kind)."""
    if "existing" in s:
        return s["existing"], "AI video (existing Canva clip)"
    sid = s.get("reuse", s["id"])
    n = by_id[sid]["segments"]
    segs = [f"clips_ai/{sid}_seg{k + 1}.mp4" for k in range(n)]
    have = [p for p in segs if os.path.exists(p)]
    if not have:
        if "--allow-missing" not in sys.argv:
            sys.exit(f"missing clips for {sid}")
        return None, "MISSING (still frame placeholder)"
    cat = f"build/v3/src_{s['id']}.mp4"
    if "reuse" in s:  # a repeat: play the reused shot from a later point, mirrored, so it isn't an obvious copy
        run(["ffmpeg", "-v", "error", "-y", "-ss", "1.0", "-i", have[0], "-vf", "hflip", "-an", "-c:v", "libx264",
             "-crf", "14", "-preset", "fast", cat])
        return cat, "AI video (repeat of " + sid + ")"
    with open("build/v3/list.txt", "w") as f:
        for p in have:
            f.write(f"file '{os.path.abspath(p)}'\n")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "build/v3/list.txt", "-an",
         "-c:v", "libx264", "-crf", "14", "-preset", "fast", cat])
    return cat, "AI video" + ("" if len(have) == n else f" ({len(have)}/{n} segments)")


segs, report = [], []
shots = SH["shots"]
for i, s in enumerate(shots):
    need = (s["t1"] - s["t0"]) + (XF if i + 1 < len(shots) else 0)
    src, kind = source_for(s)
    out = f"build/v3/seg_{i:02d}.mp4"
    if src is None:
        img = f"{PACK}/{by_id[s.get('reuse', s['id'])].get('start_image') or ''}"
        vf = "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30,format=yuv420p"
        run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", img, "-t", f"{need:.3f}", "-vf", vf,
             "-c:v", "libx264", "-crf", "18", "-preset", "fast", out])
    else:
        have = dur(src)
        speed = min(1.3, max(0.7, have / (need + 0.3)))  # natural range; trim if still too long
        vf = f"setpts=PTS/{speed:.5f}"
        if speed < 0.97:
            vf += ",minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1"
        vf += (",fps=30,scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,"
               "unsharp=5:5:0.6:5:5:0.0,eq=saturation=1.05:contrast=1.03,format=yuv420p")
        run(["ffmpeg", "-v", "error", "-y", "-i", src, "-an", "-vf", vf, "-t", f"{need:.3f}", "-c:v", "libx264",
             "-crf", "16", "-preset", "medium", out])
        got = dur(out)
        if got < need - 0.05:  # source too short even at 0.7x: hold the last frame for the remainder
            pad = f"build/v3/seg_{i:02d}_pad.mp4"
            run(["ffmpeg", "-v", "error", "-y", "-i", out, "-vf", f"tpad=stop_mode=clone:stop_duration={need - got + 0.1:.3f}",
                 "-t", f"{need:.3f}", "-c:v", "libx264", "-crf", "16", "-preset", "medium", pad])
            os.replace(pad, out)
            kind += f", last {need - got:.1f}s held"
    segs.append((s["t0"], out))
    report.append((s["id"], s["t0"], s["t1"], kind))
    print(f"{s['t0']:7.2f}-{s['t1']:7.2f}  {kind:40s} {s['id']}", flush=True)

# audio: the user's-voice narration on top; music ducked under it; SFX lightly ducked; the clip's own ambience
blessing = by_id["s22_blessing_existing"]
clip = blessing["existing"]
cspeed = dur(clip) / ((blessing["t1"] - blessing["t0"]) + XF + 0.3)
run(["ffmpeg", "-v", "error", "-y", "-i", "audio_v3/voiceover_telugu_myvoice.wav", "-i", "audio_v3/music_bed.wav",
     "-i", "audio_v3/sfx_v3.wav", "-i", clip, "-filter_complex",
     "[0:a]aformat=channel_layouts=stereo,asplit=3[v][sc1][sc2];"
     "[1:a]aformat=channel_layouts=stereo,volume=0.50[m];[m][sc1]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=600[md];"
     "[2:a]aformat=channel_layouts=stereo,volume=0.85[fx];[fx][sc2]sidechaincompress=threshold=0.05:ratio=2.5:attack=60:release=700[fxd];"
     f"[3:a]atempo={max(0.5, min(2.0, cspeed)):.5f},aformat=channel_layouts=stereo,volume=0.35,afade=t=in:d=1.2,"
     f"afade=t=out:st={blessing['t1'] - blessing['t0'] - 1.0:.2f}:d=1.6,"
     f"adelay={int(blessing['t0'] * 1000)}|{int(blessing['t0'] * 1000)},apad[amb];"
     "[v][md][fxd][amb]amix=inputs=4:normalize=0:duration=first,loudnorm=I=-15:TP=-1.5:LRA=11[out]",
     "-map", "[out]", "-ar", "48000", "-ac", "2", "audio_v3/final_mix_v3.wav"])

inputs = []
for _, p in segs:
    inputs += ["-i", p]
prep = [f"[{i}:v]fps=30,settb=AVTB,format=yuv420p[s{i}]" for i in range(len(segs))]
chain, prev = [], "s0"
for i in range(1, len(segs)):
    chain.append(f"[{prev}][s{i}]xfade=transition=fade:duration={XF}:offset={segs[i][0]:.3f}[x{i}]")
    prev = f"x{i}"
chain.append(f"[{prev}]ass=audio_v3/captions.ass:fontsdir=fonts:shaping=complex,"
             f"fade=t=in:st=0:d=1.2,fade=t=out:st={TOTAL - 2.2:.2f}:d=2.2,format=yuv420p[v]")
run(["ffmpeg", "-v", "error", "-y", *inputs, "-i", "audio_v3/final_mix_v3.wav", "-filter_complex",
     ";".join(prep + chain), "-map", "[v]", "-map", f"{len(segs)}:a", "-t", f"{TOTAL:.3f}", "-r", "30",
     "-c:v", "libx264", "-profile:v", "high", "-crf", "18", "-preset", "slow", "-pix_fmt", "yuv420p",
     "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", OUTV])
json.dump(report, open("build/v3/shot_report.json", "w"), indent=1)
print("wrote", OUTV, round(dur(OUTV), 2), "s")
