# procedural "couch + wall" aesthetic backdrop, 1080x1920, rendered sharp then defocused like a f/1.8 lens
import numpy as np, cv2, sys
W, H = 1080, 1920
rng = np.random.default_rng(7)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
# warm greige wall with soft plaster texture
wall = np.zeros((H, W, 3), np.float32)
base = np.array([196, 176, 152], np.float32)          # RGB greige
noise = cv2.GaussianBlur(rng.normal(0, 1, (H//8, W//8)).astype(np.float32), (0, 0), 2)
noise = cv2.resize(noise, (W, H))
wall[:] = base
wall += noise[..., None] * 5
# warm lamp glow upper-right, gentle falloff to the left and down
glow = np.exp(-(((xx-900)/520)**2 + ((yy-520)/620)**2))
wall *= (0.70 + 0.42*glow)[..., None]
wall += np.array([30, 16, 0], np.float32) * glow[..., None]
# vertical fluted panel strip on the left (echoes the original wood slats, but soft)
for x in range(0, 300, 34):
    shade = 0.92 + 0.08*np.cos(np.clip((xx - x)/34*2*np.pi, -np.pi, np.pi))
    m = (xx >= x) & (xx < x+34) & (yy < 940)
    wall[m] *= shade[m][..., None]
wall[(yy < 940) & (xx < 300)] *= np.array([0.80, 0.74, 0.66])
# framed art, upper-left
x0, y0, x1, y1 = 360, 230, 600, 560
wall[y0-14:y1+14, x0-14:x1+14] = [70, 58, 48]
art = np.zeros((y1-y0, x1-x0, 3), np.float32); ay = np.linspace(0, 1, y1-y0)[:, None]
art[:] = (np.array([224, 210, 190])*(1-ay) + np.array([176, 128, 96])*ay)[:, None, :] if False else 0
art[..., 0] = 220 - 60*ay; art[..., 1] = 205 - 80*ay; art[..., 2] = 185 - 90*ay
cv2.circle(art, (150, 140), 70, (200, 120, 80), -1)
wall[y0:y1, x0:x1] = art
# plant leaves silhouette on the far right
for k in range(14):
    a = rng.uniform(-2.6, -0.5); L = rng.uniform(160, 330)
    cx, cy = 1010, 960
    ex, ey = cx + L*np.cos(a), cy + L*np.sin(a)
    cv2.ellipse(wall, (int((cx+ex)/2), int((cy+ey)/2)), (int(L/2), 26), np.degrees(a), 0, 360, (70, 92, 62), -1)
# couch: backrest + cushions in soft cream boucle, from y=1080 down
couch = np.array([214, 200, 182], np.float32)
top = 940
cv2.rectangle(wall, (0, top), (W, H), couch.tolist(), -1)
# rounded back cushions
for cx0 in (-60, 330, 720, 1110):
    cv2.ellipse(wall, (cx0+195, top+150), (205, 190), 0, 0, 360, (226, 213, 196), -1)
    cv2.ellipse(wall, (cx0+195, top+170), (190, 160), 0, 0, 360, (232, 220, 204), -1)
# accent cushion (terracotta) left
cv2.ellipse(wall, (150, top+260), (150, 130), -12, 0, 360, (176, 104, 74), -1)
# shading: couch darker toward the bottom, contact shadow at backrest top
shade = np.clip((yy - top)/(H - top), 0, 1)
wall[yy >= top] *= (1 - 0.30*shade[yy >= top])[..., None]
sh = np.exp(-((yy - top)/40)**2) * 0.25
wall *= (1 - sh)[..., None]
wall += noise[..., None]*3
wall = np.clip(wall, 0, 255).astype(np.uint8)
cv2.imwrite(sys.argv[1], cv2.cvtColor(wall, cv2.COLOR_RGB2BGR))
# DSLR-style defocus: disc (bokeh) kernel instead of gaussian
r = int(sys.argv[3]) if len(sys.argv) > 3 else 26
k = np.zeros((2*r+1, 2*r+1), np.float32); cv2.circle(k, (r, r), r, 1, -1); k /= k.sum()
lin = (wall.astype(np.float32)/255)**2.2
bl = cv2.filter2D(lin, -1, k, borderType=cv2.BORDER_REFLECT)**(1/2.2)
bl = np.clip(bl*255 + rng.normal(0, 1.2, bl.shape), 0, 255).astype(np.uint8)
cv2.imwrite(sys.argv[2], cv2.cvtColor(bl, cv2.COLOR_RGB2BGR))
