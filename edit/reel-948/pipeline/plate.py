# Static background plate for the "pulled-back" framing: the source is scaled to S and
# placed bottom-aligned; the empty top/sides are filled by extending the real background
# (median frame, reflected outward, progressively blurred). No generative fill, no stretching.
import cv2, numpy as np, sys
src, out, S = sys.argv[1], sys.argv[2], float(sys.argv[3])
cap = cv2.VideoCapture(src); n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); fr = []
for i in np.linspace(0, n - 2, 45).astype(int):
    cap.set(cv2.CAP_PROP_POS_FRAMES, i); ok, f = cap.read()
    if ok: fr.append(f)
med = np.median(np.stack(fr), axis=0).astype(np.uint8)
W, H = 1080, 1920; w, h = round(W * S), round(H * S); x0 = (W - w) // 2; y0 = H - h
sm = cv2.resize(med, (w, h), interpolation=cv2.INTER_AREA)
big = cv2.copyMakeBorder(sm, y0, 0, 0, 0, cv2.BORDER_REFLECT_101)          # wall/slats continue upward
big = cv2.copyMakeBorder(big, 0, 0, x0, W - w - x0, cv2.BORDER_REPLICATE)   # sides: smooth continuation, no mirrored body
# distance from the placed video -> blur strength grows outward
mask = np.zeros((H, W), np.uint8); mask[y0:, x0:x0 + w] = 255
dist = cv2.distanceTransform(255 - mask, cv2.DIST_L2, 5)
b1 = cv2.GaussianBlur(big, (0, 0), 6); b2 = cv2.GaussianBlur(big, (0, 0), 34)
a = np.clip(dist / 45, 0, 1)[..., None]
plate = (b1 * (1 - a) + b2 * a)
plate *= (1 - 0.18 * np.clip(dist / 300, 0, 1))[..., None]   # gentle falloff toward edges
noise = np.random.default_rng(1).normal(0, 2.2, plate.shape)
plate = np.clip(plate + noise, 0, 255).astype(np.uint8)
plate[y0:, x0:x0 + w] = sm
cv2.imwrite(out, plate); print('video box', x0, y0, w, h)
