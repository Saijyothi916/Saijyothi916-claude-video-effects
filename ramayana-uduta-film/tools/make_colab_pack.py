"""Build colab/colab_pack/: start frames, shot list (timed to the v3 narration) and prompts for Wan 2.2 TI2V-5B.

usage: python make_colab_pack.py            -> start frames + shots.json
       python make_colab_pack.py --embed <wan_dir>   -> also pre-computes the umT5 prompt embeddings (CPU)
The film timeline comes from audio_v3/timeline.json. Clip 10 (Rama's blessing) is reused, never regenerated.
"""
import json
import math
import os
import subprocess
import sys

from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE)
OUT = "colab/colab_pack"
os.makedirs(f"{OUT}/start_frames", exist_ok=True)
W, H = 1280, 704  # Wan 2.2 TI2V-5B native 16:9 size (multiples of 32)
CLIP_LEN = 121 / 24  # one generated segment = 121 frames at 24 fps = 5.04 s
MAX_STRETCH = 0.8  # assembly may slow a clip to 0.8x (motion-interpolated) to fill its window

STYLE = ("High-end stylised 3D animated Indian mythological feature film, like a big-budget animation studio. "
         "Cinematic lighting, warm golden-hour sun, volumetric light, rich saffron, gold and ocean-blue colours, "
         "detailed textures, smooth natural motion, shallow depth of field.")
RAMA = ("Lord Rama: blue skin on his face, neck, arms and both hands, kind calm face, white and red tilak, long dark "
        "curly hair tied in a top bun with a gold crown, gold earrings and necklaces, yellow silk dhoti and drape.")
HANUMAN = ("Lord Hanuman: strong monkey warrior with a pink-brown face, gold ornate crown, white tilak, red sash, "
           "gold necklaces and armbands, holding a golden gada.")
SQUIRREL = ("A small Indian palm squirrel with sandy brown fur, exactly three pale stripes along its back, big dark "
            "eyes and a bushy tail, realistic squirrel anatomy and movement.")
VANARAS = "Muscular monkey warriors (vanaras) in simple dhotis, saffron flags on poles."
NEG = ("text, captions, subtitles, watermark, logo, letters on flags, blurry, low quality, jpeg artifacts, deformed, "
       "distorted face, extra limbs, extra fingers, mutated hands, melting, morphing, flicker, static frame, "
       "pink or skin-coloured hands on Rama, human skin tone on Rama, still image, slideshow")

# start: (panel or clip frame, crop box as fractions x0,y0,x1,y1) or None for text-to-video
SHOTS = [
    dict(id="s01_ocean", t0=0.0, start=None, cast="",
         motion="Aerial shot gliding low over a vast endless ocean at sunrise, big waves rolling continuously, sea "
                "spray, the sun rising through soft clouds, far on the horizon a misty island with a fortress."),
    dict(id="s02_rama_shore", t0=5.6, start=("p01_rama", (0, 0, 1, 0.75)), cast=RAMA,
         motion="Rama stands on the seashore and slowly lifts his gaze toward the far sea with determined, "
                "compassionate eyes; the sea breeze moves his hair and silk; he grips his bow."),
    dict(id="s03_sea_lanka", t0=12.0, start=None, cast="",  # text-to-video: the bridge must not exist yet
         motion="A huge open ocean with no bridge, big waves rolling and crashing on dark rocks in the foreground, "
                "the camera slowly pushes toward a distant island with a golden fortress on a hill; clouds drift."),
    dict(id="s04_army_ready", t0=19.6, start=("p04_army", (0, 0, 1, 0.88)), cast=VANARAS,
         motion="Hundreds of vanara warriors march forward across the beach carrying big boulders on their "
                "shoulders, flags fluttering in the wind, dust rising."),
    dict(id="s05_hanuman_lifts", t0=24.9, start=("p02_hanuman", (0, 0, 1, 0.6)), cast=HANUMAN,
         motion="Hanuman bends down, grips a huge boulder with both hands and powerfully lifts it up onto his "
                "shoulder, muscles straining, then turns toward the sea with a confident smile."),
    dict(id="s06_vanaras_carry", t0=33.5, start=("p10_vanaras", (0, 0.02, 1, 1)), cast=VANARAS,
         motion="Vanara warriors run along the rocky shore carrying huge boulders; a group pushes a giant rock "
                "forward step by step; water splashes around their feet."),
    dict(id="s07_stones_splash", t0=37.1, start=("p10_vanaras", (0.3, 0, 1, 0.9)), cast=VANARAS,
         motion="The warriors heave the boulders into the sea; the stones fall into the water with big white "
                "splashes and spray, waves rushing around them."),
    dict(id="s08_bridge_grows", t0=40.6, start=("p05_setu", (0, 0.25, 1, 1)), cast="",
         motion="A long stone causeway stretches across the sea; new stones drop into place at its end with "
                "splashes, waves break along the stones, the camera rises slowly to reveal the whole bridge."),
    dict(id="s09_squirrel_watches", t0=45.5, start=("p03_squirrel", (0, 0.05, 1, 0.6)), cast=SQUIRREL,
         motion="The little squirrel sits on a rock watching the work, ears twitching, nose sniffing, it tilts its "
                "head curiously and blinks."),
    dict(id="s10_squirrel_decides", t0=53.3, start=("p03_squirrel", (0, 0, 1, 0.56)), cast=SQUIRREL,
         motion="Close-up: the squirrel joins its tiny paws, looks up with bright determined eyes, nods, then turns "
                "and hops down from the rock."),
    dict(id="s11_squirrel_tries", t0=62.2, start=("p09_sandrocks", (0, 0.1, 1, 0.95)), cast=SQUIRREL,
         motion="The squirrel pushes against a big rock with its tiny paws but the rock does not move; it stops, "
                "looks up thoughtfully, then runs off toward the water."),
    dict(id="s12_squirrel_water", t0=71.7, start=("p07_splash", (0, 0.1, 1, 0.95)), cast=SQUIRREL,
         motion="The squirrel runs into the shallow sea water, splashing; small waves wash over it and soak its "
                "fur; water droplets sparkle in the sunlight."),
    dict(id="s13_squirrel_sand", t0=75.1, start=("p08_sandroll", (0, 0.05, 1, 0.9)), cast=SQUIRREL,
         motion="The wet squirrel rolls over and over in the golden sand on the beach, sand sticking to its wet "
                "fur, sand particles flying around."),
    dict(id="s14_squirrel_shakes", t0=78.6, start=("p09_sandrocks", (0, 0.1, 1, 0.95)), cast=SQUIRREL,
         motion="The sandy squirrel runs onto the bridge stones and shakes its whole body; sand pours off its fur "
                "and falls into the gaps between the stones."),
    dict(id="s15_repeat_water", t0=83.8, reuse="s12_squirrel_water"),
    dict(id="s16_repeat_sand", t0=86.2, reuse="s13_squirrel_sand"),
    dict(id="s17_keeps_helping", t0=89.0, start=("p09_sandrocks", (0, 0, 1, 0.85)), cast=SQUIRREL,
         motion="The squirrel runs back and forth tirelessly between the beach and the bridge stones, dropping "
                "sand between the rocks each time."),
    dict(id="s18_vanaras_laugh", t0=94.1, start=("p10_vanaras", (0.05, 0.05, 0.95, 0.95)), cast=VANARAS,
         motion="Some vanara warriors stop working, look down at a tiny squirrel near their feet, point at it and "
                "laugh, shaking their heads with amused faces."),
    dict(id="s19_squirrel_continues", t0=102.3, start=("p08_sandroll", (0.1, 0.05, 1, 0.95)), cast=SQUIRREL,
         motion="The squirrel ignores everything and keeps working, shaking sand from its fur and scurrying "
                "forward with determination."),
    dict(id="s20_hanuman_notices", t0=106.1, start=("p02_hanuman", (0, 0.02, 1, 0.62)), cast=HANUMAN,
         motion="Hanuman turns his head and looks down, notices the little squirrel, his eyebrows rise in surprise "
                "and his face softens into a warm, admiring smile."),
    dict(id="s21_rama_turns", t0=111.0, start=("clip10", 0.0), cast=RAMA + " " + SQUIRREL,
         motion="Rama, kneeling on the beach by the sea, slowly turns his head from the sea toward the little "
                "squirrel on the rock and smiles lovingly; gentle waves roll behind."),
    dict(id="s22_blessing_existing", t0=116.4, existing="clips/clip10_blessing_bluehand.mp4"),
    dict(id="s23_message", t0=133.3, start=("p06_blessing", (0, 0, 1, 0.95)), cast=RAMA + " " + HANUMAN + " " + SQUIRREL,
         motion="Rama gently strokes the squirrel and smiles; the squirrel closes its eyes peacefully; Hanuman "
                "behind joins his palms respectfully; warm light glows, the camera slowly circles them."),
    dict(id="s24_sunset", t0=145.5, start=("p12_sunset", (0.05, 0, 0.95, 1)), cast=RAMA + " " + HANUMAN + " " + SQUIRREL,
         motion="Seen from behind, Rama, Hanuman and the little squirrel sit together on the rocks watching the "
                "completed stone bridge stretch across the golden sunset sea; waves move, the sun glows, the "
                "camera slowly pulls back and rises."),
]


def crop_fit(img, box):
    w, h = img.size
    x0, y0, x1, y1 = box
    img = img.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
    s = max(W / img.width, H / img.height)
    img = img.resize((math.ceil(img.width * s), math.ceil(img.height * s)), Image.LANCZOS)
    ox, oy = (img.width - W) // 2, 0  # keep the top (heads, crowns) when the frame must lose height
    return img.crop((ox, oy, ox + W, oy + H))


def main():
    tl = json.load(open("audio_v3/timeline.json", encoding="utf8"))
    total = tl["total"]
    shots = []
    for i, s in enumerate(SHOTS):
        t1 = SHOTS[i + 1]["t0"] if i + 1 < len(SHOTS) else total
        d = dict(id=s["id"], t0=round(s["t0"], 2), t1=round(t1, 2))
        if "reuse" in s:
            d["reuse"] = s["reuse"]
        elif "existing" in s:
            d["existing"] = s["existing"]
        else:
            d["segments"] = max(1, math.ceil((t1 - s["t0"]) / (CLIP_LEN / MAX_STRETCH)))
            d["prompt"] = " ".join(x for x in (s["motion"], s["cast"], STYLE) if x)
            if s["start"] is None:
                d["start_image"] = None
            else:
                src, box = s["start"]
                if src == "clip10":
                    fr = "build/clip10_frame0.png"
                    subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-i", "clips/clip10_blessing_bluehand.mp4",
                                           "-frames:v", "1", fr])
                    img = Image.open(fr).convert("RGB")
                    box = (0, 0, 1, 1)
                else:
                    img = Image.open(f"panels_hd/{src}.png").convert("RGB")
                name = f"{s['id']}.png"
                crop_fit(img, box).save(f"{OUT}/start_frames/{name}")
                d["start_image"] = f"start_frames/{name}"
        shots.append(d)
    json.dump({"negative_prompt": NEG, "width": W, "height": H, "fps": 24, "frames_per_segment": 121,
               "total_seconds": round(total, 2), "shots": shots},
              open(f"{OUT}/shots.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    gen = [s for s in shots if "segments" in s]
    print(f"{len(shots)} shots, {len(gen)} to generate, {sum(s['segments'] for s in gen)} segments of 5 s")
    for s in shots:
        print(f"  {s['id']:26s} {s['t0']:6.1f}-{s['t1']:6.1f}  "
              + (f"{s['segments']} seg" if 'segments' in s else s.get('reuse') or s.get('existing')))

    if "--embed" in sys.argv:
        embed(sys.argv[sys.argv.index("--embed") + 1], shots, NEG)


def embed(wan_dir, shots, neg):
    """umT5-XXL prompt embeddings, computed once on CPU so Colab never has to load the 11 GB text encoder."""
    import torch
    from transformers import AutoTokenizer, UMT5EncoderModel
    tok = AutoTokenizer.from_pretrained(os.path.join(wan_dir, "tokenizer"))
    te = UMT5EncoderModel.from_pretrained(os.path.join(wan_dir, "text_encoder"), torch_dtype=torch.bfloat16,
                                          low_cpu_mem_usage=True).eval()
    out = {}
    texts = {s["id"]: s["prompt"] for s in shots if "prompt" in s}
    texts["__negative__"] = neg
    for k, t in texts.items():
        ids = tok([t], max_length=512, truncation=True, add_special_tokens=True, return_tensors="pt")
        with torch.no_grad():
            e = te(ids.input_ids, attention_mask=ids.attention_mask).last_hidden_state[0]
        out[k] = e.to(torch.float16).clone()  # real tokens only; the notebook zero-pads to 512 like the Wan pipeline
        print("embedded", k, tuple(e.shape), flush=True)
    torch.save(out, f"{OUT}/prompt_embeds.pt")
    print("wrote", f"{OUT}/prompt_embeds.pt")


if __name__ == "__main__":
    main()
