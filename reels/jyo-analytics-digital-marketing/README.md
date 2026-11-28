# Jyo.analytics: Digital Marketing reel (Telugu)

`JYO_ANALYTICS_DM_Reel.mp4`: 1080×1920, 30 fps, H.264 + AAC, 44.5 s, about -14 LUFS.

Paper-cutout animated reel built around the original Telugu voice-over.

- `source/reel.html`: all scenes, subtitles and timing (`SCENES`, `SUBS`); call `render(t)` to draw a frame.
- `source/renderall.js`: renders every frame with Playwright. It needs `build/env.js`, the voice envelope used for lip movement.
- `source/audio.py`: synthesised music bed (about 10% of voice level) and paper SFX, mixed under the voice-over.

To re-time a subtitle, edit `SUBS` in `reel.html` and re-render.
