"""Website layer: tour sections played at 1x then held, 0.2 s crossfades, cropped to the card (1080 x crop_h)."""
import json, subprocess, sys, numpy as np, os
TOUR = "/root/.claude/uploads/af202dc0-2983-5f7a-a9d7-63e288ef7c2b/885538de-jyo-analytics-home-tour.mp4"
cfg = json.load(open(sys.argv[1])); out = sys.argv[2]
fps = cfg["fps"]; H = cfg["crop_h"]; W = 1080
raw = subprocess.run(["ffmpeg","-v","error","-i",TOUR,"-vf",f"crop={W}:{H}:0:0","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True,check=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3); N = len(fr)
def src(t): return fr[min(N - 1, int(round(t * fps)))]
secs = cfg["sections"]; total = int(round(cfg["end"] * fps))
def section_frames(s, nframes):
    seq = []; pieces = s["pieces"]
    for i, (kind, a, b) in enumerate(pieces):
        if kind == "play":
            n = int(round((b - a) * fps)); seq += [a + k / fps for k in range(n)]
        else:
            n = int(round(b * fps)) if b is not None else max(0, nframes - len(seq) - sum(int(round((p[2]-p[1])*fps)) if p[0]=="play" else int(round((p[2] or 0)*fps)) for p in pieces[i+1:]))
            seq += [a] * n
    seq = seq[:nframes] + [seq[-1]] * max(0, nframes - len(seq))
    return seq
starts = [int(round(s["start"] * fps)) for s in secs] + [total]
plan = []
for i, s in enumerate(secs): plan += section_frames(s, starts[i+1] - starts[i])
XF = 6
p = subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(fps),"-i","-",
    "-c:v","libx264","-crf","12","-preset","slow","-pix_fmt","yuv420p","-tune","stillimage",out], stdin=subprocess.PIPE)
for f in range(total):
    img = src(plan[f]).astype(np.float32)
    # crossfade from previous section's last frame
    for i in range(1, len(secs)):
        b = starts[i]
        if b <= f < b + XF:
            prev = src(plan[b - 1]).astype(np.float32); a = (f - b + 1) / (XF + 1)
            img = prev * (1 - a) + img * a
    p.stdin.write(img.astype(np.uint8).tobytes())
p.stdin.close(); p.wait(); print("frames", total)
