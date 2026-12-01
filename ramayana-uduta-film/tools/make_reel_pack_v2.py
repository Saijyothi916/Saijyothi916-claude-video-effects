"""Reel v2 shot list: same shots as v1 plus r07b (the squirrel thinking), timed from audio_reel_v2/timeline.json.

usage: python make_reel_pack_v2.py
Writes colab/reel_pack_v2/ (shots.json + the one new start frame). Existing v1 clips in clips_reel/ are reused.
Each shot is anchored to a narration line (cue); it starts halfway through the pause before that line.
"""
import json
import os

from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE)
OUT = "colab/reel_pack_v2"
os.makedirs(f"{OUT}/start_frames", exist_ok=True)
W, H = 720, 1248

v1 = {s["id"]: s for s in json.load(open("colab/reel_pack/shots.json", encoding="utf8"))["shots"]}
# shot id, cue it starts on (None = from 0), fraction into that cue (r05 starts mid-sentence)
PLAN = [("r01_ocean", None, 0), ("r02_rama", 1, 0), ("r03_army", 2, 0), ("r04_hanuman_lifts", 3, 0),
        ("r05_stones_splash", 3, 0.5), ("r06_squirrel_watches", 4, 0), ("r07b_squirrel_thinks", 6, 0),
        ("r07_squirrel_decides", 8, 0), ("r08_squirrel_water", 9, 0), ("r09_squirrel_sand", 10, 0),
        ("r10_squirrel_shakes", 11, 0), ("r11_vanaras_laugh", 12, 0), ("r12_squirrel_continues", 13, 0),
        ("r13_blessing_existing", 14, 0), ("r14_message", 16, 0), ("r15_sunset", 17, 0)]

tl = json.load(open("audio_reel_v2/timeline.json", encoding="utf8"))
cues = tl["cues"]
total = round(tl["total"], 2)


def start_of(ci, frac):
    if ci is None:
        return 0.0
    c = cues[ci]
    if frac:
        return round(c["start"] + frac * (c["end"] - c["start"]), 2)
    prev_end = cues[ci - 1]["end"] if ci else 0.0
    return round((prev_end + c["start"]) / 2, 2)


# the new close-up: the squirrel's face from the same art, zoomed in a little
src = Image.open("panels_hd/p03_squirrel.png").convert("RGB")
w, h = src.size
ch = h * 0.78
cw = ch * W / H
x0 = 0.44 * w - cw / 2
src.crop((int(x0), 0, int(x0 + cw), int(ch))).resize((W, H), Image.LANCZOS).save(f"{OUT}/start_frames/r07b.png")

shots = []
for i, (sid, ci, frac) in enumerate(PLAN):
    t0 = start_of(ci, frac)
    t1 = start_of(*PLAN[i + 1][1:]) if i + 1 < len(PLAN) else total
    if sid == "r07b_squirrel_thinks":
        d = dict(id=sid, t0=t0, t1=t1, segments=1, embed="s09_squirrel_watches",
                 start_image="start_frames/r07b.png")
    else:
        d = {k: v for k, v in v1[sid].items() if k not in ("t0", "t1")}
        d.update(t0=t0, t1=t1)
        if str(d.get("start_image", "")).startswith("start_frames/"):
            d["start_image"] = "../reel_pack/" + d["start_image"]
    shots.append(d)
json.dump({"width": 480, "height": 832, "fps": 24, "frames_per_segment": 121, "total_seconds": total,
           "embeddings": "../colab_pack/prompt_embeds.pt", "shots": shots},
          open(f"{OUT}/shots.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
for s in shots:
    print(f"{s['t0']:6.2f}-{s['t1']:6.2f} ({s['t1'] - s['t0']:4.1f}s)  {s['id']}")
