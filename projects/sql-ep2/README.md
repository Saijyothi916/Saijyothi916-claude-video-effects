# SQL Series – Episode 2: Tables, Columns, Rows

- `SQL_Episode2_Tables_Reel.mp4` – final 1080×1920 Reel (original footage, face and voice).
- `SQL_Episode2_captions.srt` – the exact Telugu/English captions with timings.
- `reel.py` – graphics, captions and the DSLR finish (background softening, vignette).
- `music.py` – the soft original background pad (no samples).

Steps: ffmpeg vidstab (stabilise) + denoise + grade + CAS sharpen → `reel.py` → AAC audio made from
the original recording (high-pass, FFT/NLM denoise, presence EQ, gentle compression, −15 LUFS) mixed
with `music.py` at −27 dB, ducked under the voice.
