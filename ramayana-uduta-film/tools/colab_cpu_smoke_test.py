# CPU smoke test of the Colab notebook's model code (tiny size, 2 steps): catches loading/API errors without a GPU.
# Paths below are from the machine where it was run; adjust PACK before reuse.
# Same calls as the notebook (Steps 5-9), on CPU, tiny size, to catch API/loading errors.
import torch, time, numpy as np, json, os
from PIL import Image
from huggingface_hub import snapshot_download, hf_hub_download
from diffusers import WanImageToVideoPipeline, WanPipeline, WanTransformer3DModel, AutoencoderKLWan, GGUFQuantizationConfig
from diffusers.utils import export_to_video
torch.set_num_threads(4)
PACK = '/home/user/Saijyothi916-claude-video-effects/ramayana-uduta-film/colab/colab_pack'
BASE = snapshot_download('Wan-AI/Wan2.2-TI2V-5B-Diffusers', allow_patterns=['model_index.json','scheduler/*','vae/*','transformer/config.json'])
GGUF = hf_hub_download('QuantStack/Wan2.2-TI2V-5B-GGUF', 'Wan2.2-TI2V-5B-Q8_0.gguf')
DTYPE = torch.float32  # CPU test; Colab uses float16
t = time.time()
transformer = WanTransformer3DModel.from_single_file(GGUF, quantization_config=GGUFQuantizationConfig(compute_dtype=DTYPE),
                                                     config=BASE, subfolder='transformer', torch_dtype=DTYPE)
vae = AutoencoderKLWan.from_pretrained(BASE, subfolder='vae', torch_dtype=torch.float32)
pipe_i2v = WanImageToVideoPipeline.from_pretrained(BASE, transformer=transformer, vae=vae, text_encoder=None, tokenizer=None, torch_dtype=DTYPE)
pipe_t2v = WanPipeline(tokenizer=None, text_encoder=None, vae=pipe_i2v.vae, scheduler=pipe_i2v.scheduler,
                       transformer=pipe_i2v.transformer, expand_timesteps=True)  # same model, for the 2 shots without a start image
print('loaded in %.0fs; expand_timesteps=%s' % (time.time() - t, pipe_i2v.config.expand_timesteps), flush=True)
EMB = torch.load(f'{PACK}/prompt_embeds.pt')
def emb(k):
    e = EMB[k].to(DTYPE); return torch.cat([e, torch.zeros(512 - e.shape[0], e.shape[1], dtype=DTYPE)])[None]
SH = json.load(open(f'{PACK}/shots.json'))
s = next(x for x in SH['shots'] if x['id'] == 's09_squirrel_watches')
H, W = 128, 224
for name, pipe, img in [('i2v', pipe_i2v, Image.open(f"{PACK}/{s['start_image']}").convert('RGB').resize((W, H))), ('t2v', pipe_t2v, None)]:
    t = time.time()
    kw = dict(prompt_embeds=emb(s['id'] if img else 's01_ocean'), negative_prompt_embeds=emb('__negative__'), height=H, width=W,
              num_frames=9, guidance_scale=5.0, num_inference_steps=2, generator=torch.Generator().manual_seed(1))
    out = (pipe(image=img, **kw) if img is not None else pipe(**kw)).frames[0]
    a = np.asarray(out)
    print(name, 'frames', a.shape, 'finite', np.isfinite(a).all(), 'mean %.3f' % a.mean(), '%.0fs' % (time.time() - t), flush=True)
    export_to_video(out, f'/tmp/claude-0/-home-user-Saijyothi916-claude-video-effects/2b301a5f-4cc9-5ff5-8bb6-e11ab0a4f82e/scratchpad/smoke_{name}.mp4', fps=24)
print('SMOKE TEST OK')
