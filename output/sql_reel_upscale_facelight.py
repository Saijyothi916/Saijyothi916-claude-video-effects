#!/usr/bin/env python3
"""native.mp4 (624x1112) -> sr.mp4 (1080x1920): FSRCNN x2 upscale, sharpen, soft face light."""
import cv2, numpy as np, subprocess, sys, json
from multiprocessing import Pool
SCR = '/tmp/claude-0/s/047167438722/scratchpad'
YUNET = '/home/user/Saijyothi916-claude-video-effects/models/yunet.onnx'
W, H = 1080, 1920

def detect_all():
    cap = cv2.VideoCapture(f'{SCR}/native.mp4'); det = None; boxes = []
    while True:
        ok, f = cap.read()
        if not ok: break
        if det is None:
            det = cv2.FaceDetectorYN.create(YUNET, '', (f.shape[1], f.shape[0]), 0.6)
        _, faces = det.detect(f)
        if faces is not None and len(faces):
            x, y, w, h = max(faces, key=lambda r: r[2] * r[3])[:4]; boxes.append([x + w / 2, y + h / 2, w, h])
        else:
            boxes.append(boxes[-1] if boxes else None)
    first = next(b for b in boxes if b is not None)
    boxes = [b if b is not None else first for b in boxes]
    a = np.array(boxes, float)
    # temporal smoothing (moving average, 9 frames)
    k = 9; pad = np.pad(a, ((k // 2, k // 2), (0, 0)), mode='edge')
    a = np.array([pad[i:i + k].mean(0) for i in range(len(a))])
    return a.tolist()

sr = None
def proc(args):
    global sr
    raw, box = args
    if sr is None:
        sr = cv2.dnn_superres.DnnSuperResImpl_create(); sr.readModel(f'{SCR}/models/FSRCNN_x2.pb'); sr.setModel('fsrcnn', 2)
    f = np.frombuffer(raw, np.uint8).reshape(1112, 624, 3)
    up = sr.upsample(f)
    up = cv2.resize(up, (W, 1923), interpolation=cv2.INTER_AREA)[1:1921].astype(np.float32)
    s = W / 624
    cx, cy, fw, fh = box[0] * s, box[1] * s - 1, box[2] * s, box[3] * s
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    m = np.exp(-(((xx - cx) / (fw * 1.25)) ** 2 + ((yy - cy - fh * 0.05) / (fh * 1.35)) ** 2))[..., None]
    # sharpen: global gentle + extra on face
    bl = cv2.GaussianBlur(up, (0, 0), 1.3)
    up = up + (up - bl) * (0.55 + 0.35 * m)
    # soft warm-white key light on face (BGR)
    # neutral white key light + gentle de-orange on the face
    lum = (up * np.array([0.114, 0.587, 0.299], np.float32)).sum(2, keepdims=True)
    up = up + (lum - up) * (0.12 * m)
    up = up * (1 + 0.11 * m) + m * np.array([9, 8, 7], np.float32)
    return np.clip(up, 0, 255).astype(np.uint8).tobytes()

if __name__ == '__main__':
    boxes = detect_all(); print('faces', len(boxes), boxes[0], flush=True)
    rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f'{SCR}/native.mp4', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
    wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                           '-c:v', 'libx264', '-crf', '10', '-preset', 'fast', '-pix_fmt', 'yuv420p', f'{SCR}/sr.mp4'], stdin=subprocess.PIPE)
    def gen():
        i = 0
        while True:
            raw = rd.stdout.read(1112 * 624 * 3)
            if len(raw) < 1112 * 624 * 3: return
            yield raw, boxes[min(i, len(boxes) - 1)]; i += 1
    only = [int(x) for x in sys.argv[1].split(',')] if len(sys.argv) > 1 else None
    with Pool(4) as p:
        for i, out in enumerate(p.imap(proc, gen(), chunksize=4)):
            wr.stdin.write(out)
            if only and i in only:
                cv2.imwrite(f'{SCR}/srchk_{i}.png', np.frombuffer(out, np.uint8).reshape(H, W, 3))
            if i % 200 == 0: print(i, flush=True)
    wr.stdin.close(); wr.wait()
