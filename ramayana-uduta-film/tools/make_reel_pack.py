"""Build colab/reel_pack/: portrait (9:16) start frames and the 1-minute reel shot list.

usage: python make_reel_pack.py
Timing comes from audio_reel/timeline.json. Prompts reuse the v3 prompt embeddings (key "embed"), so the
text encoder is not needed again. r13 is the existing AI blessing clip (cropped to portrait), not generated.
"""
import json
import os
import subprocess

from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE)
OUT = "colab/reel_pack"
os.makedirs(f"{OUT}/start_frames", exist_ok=True)
W, H = 720, 1248  # portrait; generation runs at 480x832 (same 0.577 ratio)

# id, start time, start source (panel, centre-x of the portrait crop) or None for text-to-video, v3 prompt to reuse
SHOTS = [
    ("r01_ocean", 0.0, None, "s01_ocean"),
    ("r02_rama", 2.9, ("p01_rama", 0.60), "s02_rama_shore"),
    ("r03_army", 9.3, ("p04_army", 0.36), "s04_army_ready"),
    ("r04_hanuman_lifts", 13.0, ("p02_hanuman", 0.55), "s05_hanuman_lifts"),
    ("r05_stones_splash", 16.3, ("p10_vanaras", 0.66), "s07_stones_splash"),
    ("r06_squirrel_watches", 19.7, ("p03_squirrel", 0.47), "s09_squirrel_watches"),
    ("r07_squirrel_decides", 23.5, "chain:r06_squirrel_watches", "s10_squirrel_decides"),
    ("r08_squirrel_water", 27.4, ("p07_splash", 0.56), "s12_squirrel_water"),
    ("r09_squirrel_sand", 30.4, ("p08_sandroll", 0.76), "s13_squirrel_sand"),
    ("r10_squirrel_shakes", 33.4, ("p09_sandrocks", 0.52), "s14_squirrel_shakes"),
    ("r11_vanaras_laugh", 38.2, ("p10_vanaras", 0.45), "s18_vanaras_laugh"),
    ("r12_squirrel_continues", 41.5, ("p07_splash", 0.64), "s19_squirrel_continues"),
    ("r13_blessing_existing", 45.0, "existing", None),
    ("r14_message", 54.1, ("p06_blessing", 0.58), "s23_message"),
    ("r15_sunset", 58.3, ("p12_sunset", 0.33), "s24_sunset"),
]


def portrait(img, cx):
    w, h = img.size
    cw = h * W / H
    if cw > w:  # source narrower than 9:16: crop height instead (keep the top)
        ch = w * H / W
        img = img.crop((0, 0, w, int(ch)))
    else:
        x0 = min(max(0, cx * w - cw / 2), w - cw)
        img = img.crop((int(x0), 0, int(x0 + cw), h))
    return img.resize((W, H), Image.LANCZOS)


tl = json.load(open("audio_reel/timeline.json", encoding="utf8"))
total = round(tl["total"], 2)
out = []
for i, (sid, t0, src, embed) in enumerate(SHOTS):
    t1 = SHOTS[i + 1][1] if i + 1 < len(SHOTS) else total
    d = dict(id=sid, t0=t0, t1=t1)
    if src == "existing":
        d["existing"] = "clips/clip10_blessing_bluehand.mp4"
    else:
        d.update(segments=1, embed=embed, start_image=None)
        if isinstance(src, str) and src.startswith("chain:"):
            d["start_image"] = src  # continue from the last frame of that shot's clip
        elif src:
            panel, cx = src
            portrait(Image.open(f"panels_hd/{panel}.png").convert("RGB"), cx).save(f"{OUT}/start_frames/{sid}.png")
            d["start_image"] = f"start_frames/{sid}.png"
    out.append(d)
json.dump({"width": 480, "height": 832, "fps": 24, "frames_per_segment": 121, "total_seconds": total,
           "embeddings": "../colab_pack/prompt_embeds.pt", "shots": out},
          open(f"{OUT}/shots.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
print(len(out), "shots;", sum(1 for s in out if "segments" in s), "to generate; total", total, "s")
