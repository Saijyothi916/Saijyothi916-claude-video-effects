# Reel pipeline (VID_20261207_171527_553)

Talking-head Tenglish reel → 1080×1920 Instagram Reel.

1. `tools/matte.py` — person matte per frame (u2net_human_seg), keyframes with birefnet-portrait build a gate.
2. `tools/couchwall.py` — procedural couch + wall backdrop, defocused with a disc (bokeh) kernel.
3. `tools/align.py` — aligns the provided script word-by-word to the audio (energy chunks + syllable weighting + Whisper anchors).
4. `tools/render.py` — composite, DSLR-style grade (luma sharpening, clarity, tone, LED spill removal), virtual camera, word-by-word captions with keyword highlights, strategy chips, end card.
5. Audio: highpass, FFT denoise, downward expander (room tail), voice EQ, de-esser, compression, two-pass loudnorm to −14 LUFS / −1.5 dBTP.
