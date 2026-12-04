# Reel 948: Meta Ads on ₹100–200/day (Jyo.analytics)

Final: `Jyo_MetaAds_Reel_1080x1920.mp4` (1080×1920, 30 fps, 41.4 s, −13.9 LUFS, TP −1.5 dB)

Current version (v4, redesign): jet-black dress, face-first 2 s hook, face-drop layout with story graphics above, synced word subtitles, original synthesised music bed.

Pipeline:
1. `pipeline/base.py <src> base_black.mp4 mask.mp4`: dress recolour to jet black (`recolor.py`, face protected with YuNet) + grade, and a per-frame person mask (MediaPipe selfie_multiclass) for the text-behind-head moments
2. Voice: highpass 80 Hz, light afftdn, EQ, de-esser, gentle compressor (`voice.wav`)
3. `pipeline/music.py music.wav`: original underscore (pad + arpeggio + soft pulse), royalty-free by construction
4. `captions_src.py` → `pipeline/remotion/captions.json`; `pipeline/remotion/src/Reel.tsx`: layout (0–2 s full frame with slight push-in → face-drop to 86% bottom panel → rise back for CTA), story beats, subtitles, background blur, floating elements
5. `master_audio.py premaster.mov --music music.wav --gap 16 --duck 34.1-35.2:-8` → −14 LUFS

Open items: ending caption says "test" (script) — audio may say "start"; CTA handle not spoken, shown on screen only.
