# per-frame person matte: u2net_human_seg every frame, gated by union of birefnet keyframe masks
import subprocess, numpy as np, os, sys, cv2
from rembg import remove, new_session
from PIL import Image
src, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
W, H = 1080, 1922
def frames():
    p = subprocess.Popen(['ffmpeg','-v','error','-i',src,'-f','rawvideo','-pix_fmt','rgb24','-'], stdout=subprocess.PIPE)
    i = 0
    while True:
        b = p.stdout.read(W*H*3)
        if len(b) < W*H*3: break
        yield i, np.frombuffer(b, np.uint8).reshape(H, W, 3); i += 1
# 1) birefnet keyframes
gate_path = os.path.join(outdir, 'gate.png')
if not os.path.exists(gate_path):
    bs = new_session('birefnet-portrait')
    keys = set(range(0, 1290, 92))
    union = np.zeros((H, W), np.float32)
    for i, f in frames():
        if i in keys:
            m = np.asarray(remove(Image.fromarray(f), session=bs, only_mask=True), np.float32)/255
            union = np.maximum(union, m); print('key', i, flush=True)
    g = (union > 0.3).astype(np.uint8)
    g = cv2.dilate(g, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (121, 121)))
    g[1150:] = 1   # lower frame: hands and body only, no chair there
    cv2.imwrite(gate_path, g*255)
gate = cv2.GaussianBlur(cv2.imread(gate_path, 0).astype(np.float32)/255, (61, 61), 0)
us = new_session('u2net_human_seg')
for i, f in frames():
    fp = os.path.join(outdir, f'{i:05d}.png')
    if os.path.exists(fp): continue
    m = np.asarray(remove(Image.fromarray(f), session=us, only_mask=True), np.float32)/255
    pass
    cv2.imwrite(fp, (m*255).astype(np.uint8))
    if i % 100 == 0: print('frame', i, flush=True)
print('DONE')
