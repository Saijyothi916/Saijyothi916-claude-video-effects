"""Local AI image generation (RealVisXL V5.0 Lightning, SDXL, openrail++) on CPU in bfloat16.

Usage: python gen_images.py <shot_id|all> [--seeds 3]
Reads shots from ../shots.json. Writes AI_Images/<shot>_s<seed>.png (768x1344, upscaled later).
"""
import json, sys, time, argparse
from pathlib import Path
import torch
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler

EP = Path(__file__).resolve().parents[1]
SHOTS = json.loads((EP / "shots.json").read_text())
MODEL = "SG161222/RealVisXL_V5.0_Lightning"

def pipe():
    torch.set_num_threads(4)
    p = StableDiffusionXLPipeline.from_pretrained(MODEL, torch_dtype=torch.bfloat16, variant="fp16", use_safetensors=True)
    p.scheduler = DPMSolverMultistepScheduler.from_config(p.scheduler.config, algorithm_type="sde-dpmsolver++", use_karras_sigmas=True)
    p.set_progress_bar_config(disable=True)
    return p

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shot"); ap.add_argument("--seeds", type=int, default=2); ap.add_argument("--seed0", type=int, default=0)
    ap.add_argument("--steps", type=int, default=6)
    a = ap.parse_args()
    p = pipe()
    style = SHOTS["style"]; neg = SHOTS["negative"]
    ids = [s for s in SHOTS["shots"]] if a.shot == "all" else a.shot.split(",")
    for sid in ids:
        sh = SHOTS["shots"][sid]
        prompt = sh["prompt"].replace("{BABA}", SHOTS["baba"]) + ", " + style
        for k in range(a.seed0, a.seed0 + a.seeds):
            seed = sh.get("seed", 1000) + k
            t = time.time()
            img = p(prompt=prompt, negative_prompt=neg + ", " + sh.get("negative", ""), width=768, height=1344,
                    num_inference_steps=a.steps, guidance_scale=sh.get("cfg", 1.8),
                    generator=torch.Generator().manual_seed(seed)).images[0]
            out = EP / "AI_Images" / f"{sid}_s{seed}.png"
            img.save(out)
            print(f"{sid} seed {seed}: {time.time() - t:.0f}s -> {out.name}", flush=True)

if __name__ == "__main__":
    main()
