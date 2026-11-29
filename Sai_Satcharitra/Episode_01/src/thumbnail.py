"""Instagram cover (1080x1920). All text is kept inside the centre 4:5 crop (y 285..1635) used by the profile grid."""
import json
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageDraw
import captions as C
import render as R

EP = Path(__file__).resolve().parents[1]
TL = json.loads((EP / "timeline.json").read_text())

def main():
    sh = next(s for s in TL["shots"] if s["id"] == TL.get("thumbnail_shot", "s2"))
    shot = R.prep_shot(dict(sh, start=0, end=1, cam={"from": TL.get("thumbnail_cam", [1.1, 0.5, 0.36]), "to": TL.get("thumbnail_cam", [1.1, 0.5, 0.36])}))
    f = R.shot_frame(shot, 0, 0)
    # darken lower area gently for text legibility
    g = np.linspace(0, 1, R.H)[:, None, None]
    f = f * (1 - 0.55 * np.clip((g - 0.55) / 0.35, 0, 1) ** 1.3)
    f = f * R.make_vignette()
    f = np.clip(f, 0, 1)
    img = Image.fromarray((f * 255).astype(np.uint8)).convert("RGBA")
    series = C.render_line([("SAI SATCHARITRA", True)], 92, weight=700, tracking=8)
    ep = C.render_line([("EPISODE 1", False)], 40, weight=500, tracking=14)
    sub = C.render_line([("The Beginning of a ", False), ("Divine Journey", True)], 56, italic=True, weight=400)
    for im in (series, sub):
        if im.width > 1000: im.thumbnail((1000, 400), Image.LANCZOS)
    y = 1010
    img.alpha_composite(ep, ((1080 - ep.width) // 2, y)); y += ep.height - 10
    img.alpha_composite(series, ((1080 - series.width) // 2, y)); y += series.height - 18
    d = ImageDraw.Draw(img); cx = 540
    for side in (-1, 1):
        for i in range(190):
            d.point((cx + side * (16 + i), y + 6), fill=(230, 190, 110, int(220 * (1 - i / 190))))
    d.polygon([(cx, y), (cx + 6, y + 6), (cx, y + 12), (cx - 6, y + 6)], fill=(240, 200, 120, 240))
    y += 22
    img.alpha_composite(sub, ((1080 - sub.width) // 2, y))
    out = EP / "Thumbnail/Ep01_cover_1080x1920.jpg"
    img.convert("RGB").save(out, quality=95)
    img.convert("RGB").crop((0, 285, 1080, 1635)).save(EP / "Thumbnail/Ep01_grid_preview_4x5.jpg", quality=92)
    print("wrote", out)

if __name__ == "__main__":
    main()
