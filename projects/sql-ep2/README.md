# SQL Series – Episode 2: Tables, Columns, Rows

- `SQL_Episode2_Tables_Reel.mp4` – final 1080×1920 Reel (original footage, face and voice).
- `SQL_Episode2_captions.srt` – the exact Telugu/English captions with timings.
- `reel.py` – graphics, captions and the DSLR finish (background softening, vignette).
- `music.py` – the soft original background pad (no samples).

Video: the ORIGINAL uploaded file is decoded once and gets only conventional per-pixel correction
(exposure, white balance, contrast, highlight roll-off), chroma-only noise reduction (skin texture kept)
and a light luma unsharp mask. No segmentation, background blur, temporal denoise, stabilisation
resampling or AI. Graphics are composited only where they are drawn.

Source damage: the uploaded file is missing a reference frame at 26.7 s, so frames 802-838
(26.73-27.93 s) decode as grey smears in every player. The render holds the last clean frame (801)
over that 1.2 s while the original audio continues. Re-uploading the untouched file from the phone
may give clean frames there.

Audio: the original recording (high-pass, FFT/NLM denoise, presence EQ, gentle compression, −15 LUFS)
mixed with `music.py` at −27 dB, ducked under the voice.
