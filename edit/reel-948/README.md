# Reel 948: Meta Ads on ₹100–200/day (Jyo.analytics)

Final: `Jyo_MetaAds_Reel_1080x1920.mp4` (1080×1920, 30 fps, 41.4 s, −13.9 LUFS, TP −1.5 dB)

Pipeline:
1. `pipeline/base.py`: burgundy outfit recolour (`recolor.py`, face masked with YuNet) + colour grade → base video
2. Voice: highpass 80 Hz, light afftdn, EQ (−2 dB @280 Hz, +2.5 dB @3.2 kHz, +1.5 dB shelf @9 kHz), de-esser, gentle compressor
3. `captions_src.py`: phrase timings (speech mask + Whisper anchors) → `pipeline/remotion/captions.json`
4. `pipeline/remotion`: camera zooms, hook, word-by-word captions, light sweeps, CTA (Remotion 4)
5. `master_audio.py` (it-reelsmaker): two-pass loudnorm to −14 LUFS

Open items: ending caption says "test" (script) — audio may say "start"; CTA handle not spoken, shown on screen only.
