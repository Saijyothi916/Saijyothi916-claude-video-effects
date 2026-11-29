"""Hi-res refinement: Lanczos-upscale chosen stills to 1024x1792 and run a light SDXL img2img pass (strength ~0.3)
to add genuine fine detail (skin, fabric, stone) without changing composition or identity.

python hires.py s1_shirdi s2_baba ...   -> AI_Images/<name>_hr.png
"""
import sys, json
from pathlib import Path
import torch
from PIL import Image
from diffusers import StableDiffusionXLImg2ImgPipeline, DPMSolverMultistepScheduler

EP = Path(__file__).resolve().parents[1]
SHOTS = json.loads((EP / "shots.json").read_text())
torch.set_num_threads(4)
p = StableDiffusionXLImg2ImgPipeline.from_pretrained("SG161222/RealVisXL_V5.0_Lightning", torch_dtype=torch.bfloat16, variant="fp16")
p.scheduler = DPMSolverMultistepScheduler.from_config(p.scheduler.config, algorithm_type="sde-dpmsolver++", use_karras_sigmas=True)
p.set_progress_bar_config(disable=True)
for name in sys.argv[1:]:
    key = name.split("_hr")[0]
    shot = SHOTS["shots"].get(key.replace("s5_blessing", "s5_blessing"), {})
    prompt = (shot.get("prompt", "") or "").replace("{BABA}", SHOTS["baba"]) + ", " + SHOTS["style"] + ", highly detailed"
    if key.startswith("s5"):
        prompt = SHOTS["baba"] + ", seated, right hand raised in blessing, old mosque interior, oil lamps, " + SHOTS["style"]
    img = Image.open(EP / "AI_Images" / f"{name}.png").convert("RGB").resize((1024, 1792), Image.LANCZOS)
    out = p(prompt=prompt, negative_prompt=SHOTS["negative"], image=img, strength=0.28, num_inference_steps=12,
            guidance_scale=1.5, generator=torch.Generator().manual_seed(7)).images[0]
    out.save(EP / "AI_Images" / f"{name}_hr.png"); print("hr", name, flush=True)
