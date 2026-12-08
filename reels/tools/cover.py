# Reel cover: a clean graded frame (same look + posture as v2) with a bold hook, safe for the 3:4 grid crop.
import sys
T = float(sys.argv[3]); OUT = sys.argv[2]
src = open('/tmp/claude-0/s/038806118155/scratchpad/tools/render2.py').read().split('if A.stills:')[0]
sys.argv = ['x', sys.argv[1], 'o']; exec(src)
from PIL import ImageFilter
want = int(round(T * FPS))
for i, fr in frame_iter():
    if i == want: break
m = cv2.GaussianBlur(cv2.imread(f'{E}/matte/{i:05d}.png', 0).astype(np.float32) / 255, (0, 0), 4)
x = remap(grade(fr.astype(np.float32) / 255, m))
img = Image.fromarray(np.clip(x * 255, 0, 255).astype(np.uint8)).convert('RGBA')
# soft darkening at the bottom so the hook reads at a glance
g = np.clip((np.arange(H) - 1080) / 600, 0, 1) ** 1.3 * 0.62
shade = Image.fromarray((np.tile(g[:, None], (1, W)) * 255).astype(np.uint8))
dark = Image.new('RGBA', (W, H), (8, 6, 10, 0)); dark.putalpha(shade); img.alpha_composite(dark)
lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
sh = Image.new('L', (W, H), 0); ds = ImageDraw.Draw(sh)
def txt(xy, s, f, col, anchor='mm'):
    ds.text((xy[0] + 3, xy[1] + 7), s, font=f, fill=170, anchor=anchor); d.text(xy, s, font=f, fill=col, anchor=anchor)
# above the head
f = latin(96, b'Black'); a, b = '5 ', 'STRATEGIES'
wa = f.getlength(a); wb = f.getlength(b); x0 = 530 - (wa + wb) / 2
txt((x0, 322), a, f, GOLD, 'lm'); txt((x0 + wa, 322), b, f, WHITE, 'lm')
# hook, lower third
fl = latin(80, b'ExtraBold'); ft = telugu(76); s1, s2 = 'Followers ', 'ఉన్నారు…'
w1 = fl.getlength(s1); w2 = ft.getlength(s2); x1 = 540 - (w1 + w2) / 2
txt((x1, 1300), s1, fl, WHITE, 'ls'); txt((x1 + w1, 1300), s2, ft, WHITE, 'ls')
fb = latin(122, b'Black'); s3 = 'NO ORDERS?'; w3 = fb.getlength(s3)
d.rounded_rectangle((540 - w3 / 2 - 40, 1350, 540 + w3 / 2 + 40, 1510), 30, fill=CORAL + (255,))
d.text((540, 1432), s3, font=fb, fill=WHITE, anchor='mm')
fs = latin(44, b'Bold'); txt((540, 1585), 'Turn followers into customers', fs, (240, 232, 220, 255))
sd = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd.putalpha(sh.filter(ImageFilter.GaussianBlur(10)))
img.alpha_composite(sd); img.alpha_composite(lay)
img.convert('RGB').save(OUT, quality=95)
