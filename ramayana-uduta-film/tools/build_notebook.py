"""Write colab/Ramayana_Squirrel_Animation.ipynb (beginner-friendly, free Colab T4, Wan 2.2 TI2V-5B GGUF)."""
import json
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cells = []


def md(s):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n").splitlines(True)})


def code(s):
    cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                  "source": s.strip("\n").splitlines(True)})


md("""
# 🐿️ చిన్న ఉడుత… గొప్ప భక్తి: animated clips (free Google Colab)

This notebook turns the film's character art into **real animated video clips** (characters actually move),
using the free open-source model **Wan 2.2 TI2V-5B** (Apache-2.0, commercial use allowed) on Colab's **free T4 GPU**.

**What you need:** a free Google account, and the file `colab_pack.zip` (start images, prompts and the shot list).

**How to use it (no coding):**
1. Menu **Runtime → Change runtime type → T4 GPU → Save**.
2. Run the cells **one by one, from top to bottom** (click ▶ on each cell, wait until it finishes).
3. Clips are saved to your Google Drive in `ramayana_clips/`. If Colab disconnects, just run the cells again
   from the top: finished clips are kept and skipped.
4. When all clips are done, send the folder (or the zip from the last step) back, and the film gets assembled
   with the Telugu narration, captions, music and sound effects.

The existing **Rama blessing clip is reused**; it is not generated here.
""")

md("""
## Step 1: Check the GPU
You should see **Tesla T4** (or another NVIDIA GPU). If you see an error, do Runtime → Change runtime type → T4 GPU.
""")
code("""
!nvidia-smi --query-gpu=name,memory.total --format=csv
import torch
assert torch.cuda.is_available(), "No GPU! Runtime -> Change runtime type -> T4 GPU, then run this cell again."
print("GPU ready:", torch.cuda.get_device_name(0))
""")

md("""
## Step 2: Connect Google Drive (keeps your clips safe)
A Google sign-in window opens. Allow access. Your clips go to **My Drive → ramayana_clips**.

**Put `colab_pack.zip` in My Drive (top level) before running this cell**, or upload it when Step 3 asks.
""")
code("""
from google.colab import drive
drive.mount('/content/drive')
import os
OUT = '/content/drive/MyDrive/ramayana_clips'
os.makedirs(OUT, exist_ok=True)
print('Clips will be saved to:', OUT)
""")

md("## Step 3: Load the film pack (start images, prompts, shot list)")
code("""
import os, zipfile, json
PACK_ZIP = '/content/drive/MyDrive/colab_pack.zip'
if not os.path.exists(PACK_ZIP):
    from google.colab import files
    print('colab_pack.zip not found in My Drive, please choose it now:')
    up = files.upload()
    PACK_ZIP = '/content/' + list(up)[0]
with zipfile.ZipFile(PACK_ZIP) as z:
    z.extractall('/content/pack')
PACK = '/content/pack/colab_pack' if os.path.isdir('/content/pack/colab_pack') else '/content/pack'
SHOTS = json.load(open(f'{PACK}/shots.json', encoding='utf8'))
todo = [s for s in SHOTS['shots'] if 'segments' in s]
print(len(SHOTS['shots']), 'shots in the film;', len(todo), 'to animate,',
      sum(s['segments'] for s in todo), 'clips of 5 seconds')
""")

md("""
## Step 4: Install the free software (≈2 minutes)
If Colab shows a **"Restart session"** button after this cell, click it, then continue from Step 1 again
(Drive and the pack are remembered).
""")
code("""
!pip -q install -U "diffusers>=0.35.1" "transformers>=4.51" accelerate gguf imageio imageio-ffmpeg
import diffusers, transformers
print('diffusers', diffusers.__version__, '| transformers', transformers.__version__)
""")

md("""
## Step 5: Download the model (≈8 GB, about 3–6 minutes)
* **Wan 2.2 TI2V-5B**, 8-bit GGUF version (5.4 GB), so it fits the free T4.
* The prompts were already turned into model inputs (`prompt_embeds.pt`), so the 11 GB text encoder is **not** needed.
""")
code("""
from huggingface_hub import snapshot_download, hf_hub_download
MODEL = 'Wan-AI/Wan2.2-TI2V-5B-Diffusers'
BASE = snapshot_download(MODEL, allow_patterns=['model_index.json', 'scheduler/*', 'vae/*', 'transformer/config.json'])
GGUF = hf_hub_download('QuantStack/Wan2.2-TI2V-5B-GGUF', 'Wan2.2-TI2V-5B-Q8_0.gguf')
print('model files ready')
""")

md("""
## Step 6: Load the model onto the GPU (≈2 minutes)
""")
code("""
import torch, gc
from diffusers import (WanImageToVideoPipeline, WanPipeline, WanTransformer3DModel, AutoencoderKLWan,
                       GGUFQuantizationConfig)
DTYPE = torch.float16          # T4 has no bfloat16; float16 is the fast choice
transformer = WanTransformer3DModel.from_single_file(
    GGUF, quantization_config=GGUFQuantizationConfig(compute_dtype=DTYPE),
    config=BASE, subfolder='transformer', torch_dtype=DTYPE)
vae = AutoencoderKLWan.from_pretrained(BASE, subfolder='vae', torch_dtype=torch.float32)
pipe_i2v = WanImageToVideoPipeline.from_pretrained(BASE, transformer=transformer, vae=vae,
                                                   text_encoder=None, tokenizer=None, torch_dtype=DTYPE)
pipe_i2v.to('cuda')
try:
    pipe_i2v.vae.enable_tiling()   # lowers memory when turning the result into video frames
except Exception as e:
    print('(vae tiling not available:', e, ')')
pipe_t2v = WanPipeline(tokenizer=None, text_encoder=None, vae=pipe_i2v.vae, scheduler=pipe_i2v.scheduler,
                       transformer=pipe_i2v.transformer, expand_timesteps=True)  # same model, for the 2 shots without a start image
EMB = torch.load(f'{PACK}/prompt_embeds.pt')
print('loaded; GPU memory used: %.1f GB' % (torch.cuda.memory_allocated() / 1e9))
""")

md("""
## Step 7: Settings
* `QUALITY = 'fast'` → 832×480. Roughly **10–15 min per 5-second clip** on a T4 (estimate). Good for a first pass.
* `QUALITY = 'best'` → 1280×704, the model's native size. Sharper, roughly **2–3× slower**.
* `STEPS`: 30 is a good balance (the model's default is 50: a little better, slower).
""")
code("""
QUALITY = 'fast'      # 'fast' or 'best'
STEPS = 30
GUIDANCE = 5.0
H, W = (480, 832) if QUALITY == 'fast' else (704, 1280)
FRAMES = SHOTS['frames_per_segment']   # 121 frames = 5 seconds at 24 fps
print(f'{W}x{H}, {FRAMES} frames, {STEPS} steps')
""")

md("## Step 8: Helper functions (just run it)")
code("""
import time, numpy as np
from PIL import Image
from IPython.display import Video, display
from diffusers.utils import export_to_video

def emb(key):
    e = EMB[key].to('cuda', DTYPE)
    pad = torch.zeros(512 - e.shape[0], e.shape[1], dtype=DTYPE, device='cuda')   # same padding as Wan
    return torch.cat([e, pad])[None]

NEG = emb('__negative__')

def generate(shot_id, start_img, seed, frames=FRAMES, steps=STEPS):
    g = torch.Generator('cuda').manual_seed(seed)
    args = dict(prompt_embeds=emb(shot_id), negative_prompt_embeds=NEG, height=H, width=W, num_frames=frames,
                guidance_scale=GUIDANCE, num_inference_steps=steps, generator=g)
    with torch.inference_mode():
        if start_img is None:
            out = pipe_t2v(**args).frames[0]
        else:
            out = pipe_i2v(image=start_img.convert('RGB').resize((W, H), Image.LANCZOS), **args).frames[0]
    arr = np.asarray(out)
    if not np.isfinite(arr).all() or arr.max() < 0.02:
        raise RuntimeError('The clip came out black or broken (float16 overflow). See Troubleshooting.')
    return out

def to_pil(frame):
    a = np.asarray(frame)
    a = (a * 255).clip(0, 255).astype('uint8') if a.dtype != np.uint8 else a
    return Image.fromarray(a)

def run_shot(s, seed=None, force=False):
    seed = seed if seed is not None else 1000 + SHOTS['shots'].index(s)
    start = Image.open(f"{PACK}/{s['start_image']}") if s.get('start_image') else None
    for k in range(s['segments']):
        path = f"{OUT}/{s['id']}_seg{k + 1}.mp4"
        if os.path.exists(path) and not force:
            print('✓ already done:', os.path.basename(path))
            start = to_pil(_last_frame(path))
            continue
        t = time.time()
        frames = generate(s['id'], start, seed + k)
        export_to_video(frames, path, fps=24)
        print(f"✓ {os.path.basename(path)}  ({(time.time() - t) / 60:.1f} min)")
        start = to_pil(frames[-1])   # the next 5 s continue from the last frame
        gc.collect(); torch.cuda.empty_cache()

def _last_frame(path):
    import imageio.v3 as iio
    return iio.imread(path, index=-1) / 255.0
print('ready')
""")

md("""
## Step 9: Quick test (≈3 minutes)
Makes a short, low-quality test clip of the squirrel to check everything works. It is **not** used in the film.
You should see the squirrel move. If it is black, see Troubleshooting at the bottom.
""")
code("""
s = next(x for x in SHOTS['shots'] if x['id'] == 's09_squirrel_watches')
t = time.time()
test = generate(s['id'], Image.open(f"{PACK}/{s['start_image']}"), 7, frames=33, steps=12)
export_to_video(test, '/content/test.mp4', fps=24)
print(f'test took {(time.time() - t) / 60:.1f} min')
display(Video('/content/test.mp4', embed=True, width=640))
""")

md("""
## Step 10: Make ALL the clips 🎬
Runs through every shot in story order and saves each clip to Drive. It takes several hours in total, so
**it will probably need 2–3 Colab sessions** (the free GPU has a daily limit). Just come back later, run
Steps 1–8 again, then this cell: finished clips are skipped automatically.
""")
code("""
for s in SHOTS['shots']:
    if 'segments' not in s:
        print('—', s['id'], '(reused:', s.get('reuse') or s.get('existing'), ')')
        continue
    print(f"\\n▶ {s['id']}  ({s['segments']} clip(s), film time {s['t0']}–{s['t1']} s)")
    run_shot(s)
print('\\nALL CLIPS DONE ✅')
""")

md("## Step 11: Watch a shot")
code("""
SHOT = 's12_squirrel_water'     # change this to any shot id from the list above
for f in sorted(os.listdir(OUT)):
    if f.startswith(SHOT):
        print(f); display(Video(f'{OUT}/{f}', embed=True, width=640))
""")

md("""
## Step 12 (optional): Redo a shot you don't like
AI video is random: a different `SEED` gives a different take. Change the shot id and seed, then run.
""")
code("""
SHOT = 's05_hanuman_lifts'
SEED = 2024
s = next(x for x in SHOTS['shots'] if x['id'] == SHOT)
run_shot(s, seed=SEED, force=True)
for f in sorted(os.listdir(OUT)):
    if f.startswith(SHOT):
        display(Video(f'{OUT}/{f}', embed=True, width=640))
""")

md("""
## Step 13: Rough preview of the whole film (silent, optional)
Joins the new clips in story order so you can check the flow. The real film (narration, captions, music,
the blessing clip, timing to the voice) is assembled afterwards.
""")
code("""
order = [s for s in SHOTS['shots'] if 'segments' in s]
with open('/content/list.txt', 'w') as fh:
    for s in order:
        for k in range(s['segments']):
            p = f"{OUT}/{s['id']}_seg{k + 1}.mp4"
            if os.path.exists(p):
                fh.write(f"file '{p}'\\n")
!ffmpeg -v error -y -f concat -safe 0 -i /content/list.txt -c:v libx264 -crf 23 -pix_fmt yuv420p /content/preview.mp4
display(Video('/content/preview.mp4', embed=True, width=640))
""")

md("""
## Step 14: Download all clips as one zip
Send this zip back (or share the Drive folder). If it is too big, zip it scene by scene.
""")
code("""
!cd "$OUT" && zip -q -r /content/ramayana_clips.zip *.mp4 && ls -lh /content/ramayana_clips.zip
from google.colab import files
files.download('/content/ramayana_clips.zip')
""")

md("""
---
## Troubleshooting
* **"CUDA out of memory"**: Runtime → Restart session, set `QUALITY = 'fast'` in Step 7, run again.
* **Black or broken clip (float16 overflow)**: in Step 6 change `DTYPE = torch.float16` to
  `DTYPE = torch.float32`, then run Steps 6–8 again. It is much slower but stable.
* **"You cannot currently connect to a GPU"**: the free daily GPU limit is used up. Try again later
  (often the next day). Your finished clips are safe in Drive.
* **Disconnected / session ended**: normal on free Colab (idle ≈90 min, max ≈12 h). Run Steps 1–8 again,
  then Step 10. Finished clips are skipped.
* **A shot looks wrong** (face changes, odd hands): redo it in Step 12 with a new seed; try 2–3 seeds.

Licences: Wan 2.2 (Apache-2.0); GGUF conversion by QuantStack (same terms); diffusers (Apache-2.0).
""")

nb = {"nbformat": 4, "nbformat_minor": 5, "cells": cells,
      "metadata": {"accelerator": "GPU", "colab": {"provenance": [], "gpuType": "T4"},
                   "kernelspec": {"display_name": "Python 3", "name": "python3"},
                   "language_info": {"name": "python"}}}
os.makedirs(os.path.join(HERE, "colab"), exist_ok=True)
p = os.path.join(HERE, "colab", "Ramayana_Squirrel_Animation.ipynb")
json.dump(nb, open(p, "w", encoding="utf8"), ensure_ascii=False, indent=1)
print("wrote", p, len(cells), "cells")
