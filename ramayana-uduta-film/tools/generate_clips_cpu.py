"""Generate every AI clip of the shot list on this machine's CPU with FastWan 2.2 TI2V-5B (3-step DMD distilled).

usage: python generate_clips_cpu.py [--size 480x832] [--only id,id] [--frames 121]
Real image-to-video / text-to-video generation (not image animation). Resumable: finished clips are skipped.
Model: FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers (Apache-2.0), run in bfloat16 (the CPU has AMX-bf16).
Inputs come from colab/colab_pack (start frames, shots.json, pre-computed prompt embeddings).
Output: clips_ai/<shot>_seg<N>.mp4 at 24 fps; multi-segment shots continue from the previous segment's last frame.
"""
import argparse
import gc
import json
import os
import time

import numpy as np
import torch
from diffusers import (AutoencoderKLWan, FlowMatchEulerDiscreteScheduler, WanImageToVideoPipeline, WanPipeline,
                       WanTransformer3DModel)
from diffusers.utils import export_to_video
from huggingface_hub import snapshot_download
from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(HERE, "colab", "colab_pack")
OUT = os.path.join(HERE, "clips_ai")


class DMDScheduler(FlowMatchEulerDiscreteScheduler):
    """FastWan's 3-step DMD schedule: timesteps 1000, 757, 522 (sigma = t / 1000), then to 0."""

    def set_timesteps(self, num_inference_steps=None, device=None, **kw):
        return super().set_timesteps(sigmas=[1.0, 0.757, 0.522], device=device)


def last_frame(path):
    """Last frame of a finished clip as a PIL image (ffmpeg, robust for any mp4)."""
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        png = os.path.join(d, "last.png")
        subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.25", "-i", path, "-update", "1",
                               "-frames:v", "100", png])
        return Image.open(png).convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", default="480x832")
    ap.add_argument("--only", default="")
    ap.add_argument("--frames", type=int, default=121)
    ap.add_argument("--seed-offset", type=int, default=0)
    ap.add_argument("--pack", default=PACK)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    pack, out = a.pack, a.out
    H, W = map(int, a.size.split("x"))
    torch.set_num_threads(os.cpu_count())
    os.makedirs(out, exist_ok=True)

    base = snapshot_download("Wan-AI/Wan2.2-TI2V-5B-Diffusers",
                             allow_patterns=["model_index.json", "scheduler/*", "vae/*", "transformer/config.json"])
    fast = snapshot_download("FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers", allow_patterns=["transformer/*"])
    dt = torch.bfloat16
    tr = WanTransformer3DModel.from_pretrained(fast, subfolder="transformer", torch_dtype=dt)
    vae = AutoencoderKLWan.from_pretrained(base, subfolder="vae", torch_dtype=dt)
    sched = DMDScheduler(num_train_timesteps=1000, shift=1.0)
    i2v = WanImageToVideoPipeline.from_pretrained(base, transformer=tr, vae=vae, text_encoder=None, tokenizer=None,
                                                  torch_dtype=dt, scheduler=sched)
    t2v = WanPipeline(tokenizer=None, text_encoder=None, vae=vae, scheduler=sched, transformer=tr,
                      expand_timesteps=True)
    meta = json.load(open(os.path.join(pack, "shots.json"), encoding="utf8"))
    emb_all = torch.load(os.path.join(pack, meta.get("embeddings", "prompt_embeds.pt")))

    def emb(k):
        e = emb_all[k].to(dt)
        return torch.cat([e, torch.zeros(512 - e.shape[0], e.shape[1], dtype=dt)])[None]

    shots = meta["shots"]
    only = set(filter(None, a.only.split(",")))
    for idx, s in enumerate(shots):
        if "segments" not in s or (only and s["id"] not in only):
            continue
        si = s.get("start_image")
        if si and si.startswith("chain:"):  # continue from the last frame of another shot's clip
            prev = sorted(f for f in os.listdir(out) if f.startswith(si[6:] + "_seg") and f.endswith(".mp4")
                          and ".part" not in f)
            if not prev:
                print("waiting for", si[6:], "- skipping", s["id"], "for now", flush=True)
                continue
            start = last_frame(os.path.join(out, prev[-1]))
        else:
            start = Image.open(os.path.join(pack, si)).convert("RGB") if si else None
        for k in range(s["segments"]):
            path = os.path.join(out, f"{s['id']}_seg{k + 1}.mp4")
            if os.path.exists(path):
                start = last_frame(path)
                print("skip (done)", os.path.basename(path), flush=True)
                continue
            t = time.time()
            g = torch.Generator().manual_seed(1000 + idx * 10 + k + a.seed_offset)
            kw = dict(prompt_embeds=emb(s.get("embed", s["id"])), height=H, width=W, num_frames=a.frames, guidance_scale=1.0,
                      num_inference_steps=3, generator=g)
            with torch.inference_mode():
                if start is None:
                    frames = t2v(**kw).frames[0]
                else:
                    frames = i2v(image=start.resize((W, H), Image.LANCZOS), **kw).frames[0]
            arr = np.asarray(frames)
            if not np.isfinite(arr).all() or arr.max() < 0.02:
                print("!! broken output for", s["id"], "- retrying with another seed", flush=True)
                continue
            tmp = path + ".part.mp4"
            export_to_video(frames, tmp, fps=24)
            os.replace(tmp, path)  # only complete clips get the final name
            last = (np.clip(arr[-1], 0, 1) * 255).astype("uint8") if arr.dtype != np.uint8 else arr[-1]
            start = Image.fromarray(last)
            print(f"done {os.path.basename(path)}  {(time.time() - t) / 60:.1f} min", flush=True)
            gc.collect()
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
