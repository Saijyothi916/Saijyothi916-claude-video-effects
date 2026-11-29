"""Scene 5 identity lock: repaint ONLY the arm/hand region of the canonical Sai Baba image into a
raised-hand blessing (abhaya mudra), so the face stays pixel-identical to Scene 2.

python inpaint_blessing.py <source.png> <x0,y0,x1,y1 mask box in source px> [--seeds 4]
"""
import sys, argparse
from pathlib import Path
import numpy as np, torch
from PIL import Image, ImageFilter, ImageDraw
from diffusers import StableDiffusionXLInpaintPipeline, DPMSolverMultistepScheduler

EP = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("box"); ap.add_argument("--seeds", type=int, default=4); ap.add_argument("--strength", type=float, default=0.99)
ap.add_argument("--seed0", type=int, default=500); ap.add_argument("--tag", default="s5_inpaint"); ap.add_argument("--prompt", default="old Indian saint in white robe raising his right hand beside his shoulder, open palm facing the viewer, fingers together pointing up, gesture of blessing, realistic hand, warm lamp light, cinematic photo")
a = ap.parse_args()
torch.set_num_threads(4)
p = StableDiffusionXLInpaintPipeline.from_pretrained("SG161222/RealVisXL_V5.0_Lightning", torch_dtype=torch.bfloat16, variant="fp16")
p.scheduler = DPMSolverMultistepScheduler.from_config(p.scheduler.config, algorithm_type="sde-dpmsolver++", use_karras_sigmas=True)
p.set_progress_bar_config(disable=True)
img = Image.open(EP / "AI_Images" / a.src).convert("RGB")
if a.box.endswith(".png"):
    mask = Image.open(EP / "AI_Images" / a.box).convert("L")
else:
    x0, y0, x1, y1 = map(int, a.box.split(","))
    mask = Image.new("L", img.size, 0); ImageDraw.Draw(mask).rounded_rectangle([x0, y0, x1, y1], 40, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(12))
mask.save(EP / "AI_Images" / "s5_mask.png")
neg = "beads, necklace, rosary, mala, stole, scarf, jewellery, extra fingers, missing fingers, fused fingers, deformed hand, two hands raised, extra arms, blurry, cartoon, text"
for k in range(a.seeds):
    out = p(prompt=a.prompt, negative_prompt=neg, image=img, mask_image=mask, width=img.width, height=img.height,
            strength=a.strength, num_inference_steps=8, guidance_scale=2.0, generator=torch.Generator().manual_seed(a.seed0 + k)).images[0]
    # paste back only masked area so everything outside is untouched
    out = Image.composite(out, img, mask)
    out.save(EP / "AI_Images" / f"{a.tag}_{a.seed0 + k}.png"); print("saved", a.seed0 + k, flush=True)
