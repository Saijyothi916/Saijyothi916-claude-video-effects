"""SyncNet (Chung & Zisserman) AV offset of a talking-head video, per window.
usage: python syncrun.py VIDEO [window_s=8]
"""
import os, subprocess, sys, numpy as np, cv2, torch
from scipy.io import wavfile
from scipy import signal
import python_speech_features

REPO = "/tmp/claude-0/s/745624761416/scratchpad/syncnet_dl/syncnet_python"
sys.path.insert(0, REPO)
from SyncNetModel import S as SyncNetModelS

video = sys.argv[1]
win = float(sys.argv[2]) if len(sys.argv) > 2 else 8.0
FPS = 25

# frames at 25 fps on the file's own timestamps (SyncNet is trained at 25 fps)
p = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={FPS}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True)
tmpf = "/tmp/claude-0/s/745624761416/scratchpad/_one.png"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-frames:v", "1", tmpf], check=True)
Hd, Wd = cv2.imread(tmpf).shape[:2]
frames = np.frombuffer(p.stdout, np.uint8).reshape(-1, Hd, Wd, 3)
a = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True)
audio = np.frombuffer(a.stdout, np.int16)

det = cv2.FaceDetectorYN.create("/home/user/Saijyothi916-claude-video-effects/models/yunet.onnx", "", (Wd, Hd), 0.6)
boxes = []
for f in frames:
    _, fs = det.detect(f)
    if fs is None:
        boxes.append(boxes[-1] if boxes else None); continue
    b = max(fs, key=lambda q: q[2] * q[3])
    boxes.append((b[0] + b[2] / 2, b[1] + b[3] / 2, max(b[2], b[3]) / 2))
first = next(b for b in boxes if b is not None)
boxes = [b if b is not None else first for b in boxes]
B = np.array(boxes)
B = np.stack([signal.medfilt(B[:, k], 13) for k in range(3)], 1)
cs = 0.40
crops = []
for f, (mx, my, bs) in zip(frames, B):
    bsi = int(bs * (1 + 2 * cs))
    fr = np.pad(f, ((bsi, bsi), (bsi, bsi), (0, 0)), "constant", constant_values=110)
    my += bsi; mx += bsi
    face = fr[int(my - bs):int(my + bs * (1 + 2 * cs)), int(mx - bs * (1 + cs)):int(mx + bs * (1 + cs))]
    crops.append(cv2.resize(face, (224, 224)))
im = np.stack(crops, axis=3)[None]               # 1,H,W,3,T
im = np.transpose(im, (0, 3, 4, 1, 2))           # 1,3,T,H,W
imtv = torch.from_numpy(im.astype(np.float32))

mfcc = np.stack([np.array(i) for i in zip(*python_speech_features.mfcc(audio, 16000))])
cct = torch.from_numpy(mfcc[None, None].astype(np.float32))

model = SyncNetModelS(num_layers_in_fc_layers=1024)
state = torch.load("/tmp/claude-0/s/745624761416/scratchpad/syncnet_dl/syncnet_v2_safe.pt", map_location="cpu", weights_only=True)
own = model.state_dict()
for k, v in state.items():
    own[k].copy_(v)
model.eval()

n = min(len(crops), len(audio) // 640)
last = n - 5
imf, ccf = [], []
with torch.no_grad():
    for i in range(0, last, 50):
        rng = range(i, min(last, i + 50))
        imf.append(model.forward_lip(torch.cat([imtv[:, :, v:v + 5] for v in rng], 0)))
        ccf.append(model.forward_aud(torch.cat([cct[:, :, :, v * 4:v * 4 + 20] for v in rng], 0)))
imf = torch.cat(imf); ccf = torch.cat(ccf)
VS = 15
pad = torch.nn.functional.pad(ccf, (0, 0, VS, VS))
# dists[t, k] = distance between video t and audio t + (k - VS)
D = torch.stack([torch.nn.functional.pairwise_distance(imf[t].repeat(2 * VS + 1, 1), pad[t:t + 2 * VS + 1]) for t in range(len(imf))]).numpy()

def report(lo, hi, label):
    md = D[lo:hi].mean(0)
    k = int(np.argmin(md))
    conf = float(np.median(md) - md[k])
    sub = k
    if 0 < k < len(md) - 1:
        y0, y1, y2 = md[k - 1], md[k], md[k + 1]; den = y0 - 2 * y1 + y2
        sub = k + (0.5 * (y0 - y2) / den if den > 0 else 0)
    shift = sub - VS   # audio index that matches the video = t + shift
    # shift < 0: the matching audio is EARLIER in the file than the picture -> sound comes BEFORE the lips
    print(f"  {label}: best audio shift {shift:+.2f} frames = {shift * 40:+.0f} ms  (conf {conf:.2f}) -> " +
          (f"sound EARLY by {-shift * 40:.0f} ms" if shift < -0.25 else f"sound LATE by {shift * 40:.0f} ms" if shift > 0.25 else "in sync"))
    return shift, conf

print(video, f"{len(imf)} windows @25fps")
report(0, len(imf), "WHOLE      ")
step = int(win * FPS)
for lo in range(0, len(imf) - step // 2, step):
    report(lo, min(len(imf), lo + step), f"{lo / FPS:5.1f}-{min(len(imf), lo + step) / FPS:5.1f}s")
