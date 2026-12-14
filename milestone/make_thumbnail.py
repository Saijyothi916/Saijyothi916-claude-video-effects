#!/usr/bin/env python3
"""Reel cover for the Jyo Analytics 100-followers video: the gift-wrapped
phone shot from the reel with "Our First 100 FOLLOWERS" on top.
All text sits inside the centre 3:4 area Instagram shows on the profile grid.

Usage: python3 make_thumbnail.py <profile_screenshot.png> <out.png>
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_ivory_daylight as V  # noqa: E402
from render_100_followers import font, text_mask, gold3d, place_sprite, mask_sprite, draw_sparkle  # noqa: E402


def main():
    shot, out = sys.argv[1], sys.argv[2]
    V.init(shot)
    V.text = lambda *a, **k: None          # no reel captions on the cover
    t = 2.0                                  # ribbon still tied, camera static
    fr = np.frombuffer(V.render(int(t * V.FPS)), np.uint8).reshape(V.H, V.W, 3).astype(np.float32) / 255

    # nudge the scene down to make room for the headline
    sc, y_anchor = 0.92, 725.0       # shrink a touch about the phone's top edge after moving it down 85 px
    M = np.float32([[sc, 0, 540 * (1 - sc)], [0, sc, y_anchor - sc * (y_anchor - 85)]])
    fr = cv2.warpAffine(fr, M, (V.W, V.H), borderMode=cv2.BORDER_REFLECT)

    # soft ivory wash behind the headline for legibility
    ys = np.arange(V.H, dtype=np.float32)
    wash = np.exp(-((ys - 470) / 230) ** 2)[:, None, None]
    fr = fr * (1 - 0.55 * wash) + np.array([0.97, 0.95, 0.92], np.float32) * 0.55 * wash

    taupe = (0.33, 0.26, 0.20)
    our = text_mask("Our First", font("PlayfairDisplay-Italic.ttf", 80, 500), tracking=1)
    num = gold3d(text_mask("100", font("PlayfairDisplay.ttf", 215, 800), tracking=6), depth=8)
    fol = gold3d(text_mask("FOLLOWERS", font("PlayfairDisplay.ttf", 92, 800), tracking=12), depth=6)
    heart = V.white_heart(62)
    brand = text_mask("JYO  ANALYTICS", font("Montserrat.ttf", 34, 600), tracking=14)
    sub = text_mask("thank you for being here", font("PlayfairDisplay-Italic.ttf", 46, 500), tracking=1)

    place_sprite(fr, mask_sprite(our, taupe), V.W / 2, 330, 1, 1)
    place_sprite(fr, num, V.W / 2, 470, 1, 1, shine=0.42)
    fw, hw = fol[1].shape[1], heart[1].shape[1]
    cx = V.W / 2 - hw / 2 + 4
    place_sprite(fr, fol, cx, 612, 1, 1, shine=0.55)
    place_sprite(fr, heart, cx + fw / 2 + hw / 2 - 24, 605, 1, 1)

    # bottom: small wash + brand line
    wash2 = np.exp(-((ys - 1615) / 90) ** 2)[:, None, None]
    fr = fr * (1 - 0.5 * wash2) + np.array([0.97, 0.95, 0.92], np.float32) * 0.5 * wash2
    place_sprite(fr, mask_sprite(sub, taupe), V.W / 2, 1600, 1, 1)
    place_sprite(fr, mask_sprite(brand, (0.58, 0.44, 0.24)), V.W / 2, 1655, 1, 1)

    for x, y, s in [(210, 440, 30), (870, 400, 36), (180, 640, 18), (800, 300, 18)]:
        draw_sparkle(fr, x, y, s, 0.8, col=(1.0, 0.84, 0.55))

    img = Image.fromarray((np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8))
    img.save(out)
    # profile-grid preview (centre 3:4 crop)
    top = (V.H - 1440) // 2
    img.crop((0, top, 1080, top + 1440)).save(out.replace(".png", "_grid_preview.png"))


if __name__ == "__main__":
    main()
