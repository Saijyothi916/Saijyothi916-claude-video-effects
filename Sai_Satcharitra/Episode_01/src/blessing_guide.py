"""Paint a rough pose guide (raised right forearm + open palm facing viewer) and a matching mask for inpainting."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
EP = Path(__file__).resolve().parents[1]
im = Image.open(EP / "AI_Images/s2_baba.png").convert("RGB")
a = np.array(im)
skin = tuple(int(v) for v in a[1140:1160, 320:340].reshape(-1, 3).mean(0))
robe = tuple(int(v) for v in a[780:800, 190:210].reshape(-1, 3).mean(0))
robe_sh = tuple(int(v * 0.85) for v in robe)
g = im.copy(); d = ImageDraw.Draw(g)
# cover the old resting right forearm/hand with robe fabric
d.polygon([(175, 960), (300, 990), (415, 1075), (412, 1250), (250, 1250), (170, 1120)], fill=robe_sh)
# upper arm hanging from shoulder to elbow (wide kafni sleeve)
d.polygon([(95, 560), (215, 590), (225, 930), (80, 960)], fill=robe)
# forearm raised vertically from elbow to wrist, loose sleeve
d.polygon([(85, 940), (225, 915), (215, 700), (120, 700)], fill=robe)
# open palm facing the viewer, fingers up
d.rounded_rectangle([125, 575, 215, 705], 22, fill=skin)
for i, (x, top) in enumerate([(127, 490), (150, 470), (173, 478), (196, 500)]):
    d.rounded_rectangle([x, top, x + 20, 600], 10, fill=skin)
d.polygon([(210, 640), (240, 600), (252, 610), (222, 680)], fill=skin)  # thumb
g.save(EP / "AI_Images/s5_guide.png")
m = Image.new("L", im.size, 0); md = ImageDraw.Draw(m)
md.rounded_rectangle([50, 440, 300, 1000], 40, fill=255)
md.polygon([(160, 940), (320, 960), (418, 1060), (418, 1260), (230, 1260), (150, 1100)], fill=255)
m.filter(ImageFilter.GaussianBlur(10)).save(EP / "AI_Images/s5_mask_custom.png")
print("skin", skin, "robe", robe)
