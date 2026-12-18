# Frame-exact rough cut: one decode, trim on frame numbers, matching audio trims, single encode.
import json, subprocess, sys
edit = sys.argv[1]
cut = json.load(open(f"{edit}/cut.json"))
src = cut["sources"]["main"]["file"]
fps = 30
rngs = [(round(r["start"] * fps), round(r["end"] * fps)) for r in cut["ranges"]]
parts, labels = [], []
pre = f"[0:v]fps={fps},scale=1080:1920:flags=lanczos,setsar=1,split={len(rngs)}" + "".join(f"[v{i}]" for i in range(len(rngs))) + ";"
apre = f"[0:a]aresample=48000,asplit={len(rngs)}" + "".join(f"[a{i}]" for i in range(len(rngs))) + ";"
for i, (s, e) in enumerate(rngs):
    d = (e - s) / fps
    parts.append(f"[v{i}]trim=start_frame={s}:end_frame={e},setpts=PTS-STARTPTS[vv{i}];")
    parts.append(f"[a{i}]atrim=start={s/fps:.6f}:end={e/fps:.6f},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={max(0,d-0.012):.6f}:d=0.012[aa{i}];")
    labels.append(f"[vv{i}][aa{i}]")
fc = pre + apre + "".join(parts) + "".join(labels) + f"concat=n={len(rngs)}:v=1:a=1[v][a]"
out = f"{edit}/final.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", str(fps),
                "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out], check=True)
segs, t = [], 0.0
for s, e in rngs:
    segs.append([s / fps, t, (e - s) / fps]); t += (e - s) / fps
json.dump(segs, open(f"{edit}/segs.json", "w"))
print("segments", len(segs), "duration %.3f s, frames %d" % (t, sum(e - s for s, e in rngs)))
