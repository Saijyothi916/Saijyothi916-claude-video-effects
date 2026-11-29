# Sai Satcharitra – Reel production pipeline

A reusable pipeline for 60-second, 1080×1920, 30 fps devotional reels. Every step runs locally (CPU) with open-source models:

| Step | Script | Tool / model | Output |
|---|---|---|---|
| 1. Voiceover | `src/voiceover.py` | Kokoro-82M ONNX (Apache-2.0), female voice blend `hf_alpha` 60% + `bf_emma` 40%, phoneme overrides for Indian names | `Voiceover/voiceover.wav`, `timings.json` |
| 2. Word alignment + QC | `src/align.py` | faster-whisper `small.en` (MIT) | `Voiceover/words.json`, QC diff printout |
| 3. Music + SFX | `src/music.py` | Original synthesis in numpy: tanpura, bansuri-style flute (Raga Bhupali), temple bells, ambience | `Music/*.wav` (copyright-free, made from scratch) |
| 4. Mix | `src/mix.py` | Voice-keyed ducking (−8 dB), fades, ffmpeg loudnorm (−14 LUFS, −1.5 dBTP) | `Final/mix.wav` |
| 5. AI images | `src/gen_images.py`, `src/inpaint_blessing.py` | RealVisXL V5.0 Lightning (SDXL, CreativeML OpenRAIL++), bf16 on CPU | `AI_Images/*.png` |
| 6. Edit / render | `src/render.py` (+ `captions.py`) | OpenCV + numpy compositor → ffmpeg libx264 / AAC | `Final/*.mp4`, `Subtitles/*.srt` |
| 7. Cover | `src/thumbnail.py` | Same grade and typography | `Thumbnail/*.jpg` |

## Per-episode configuration

- `episode.json`: narration lines (exact script), pauses, voice blend and speed, video specs.
- `shots.json`: image prompts and seeds. `{BABA}` expands to the fixed Sai Baba description, which keeps his appearance consistent.
- `timeline.json`: shot timings, camera moves `[zoom, cx, cy]` (from → to), light-ray source, lamp flicker, particles, caption layout.
- `AI_Images/reference/sai_baba_reference.png`: the canonical Sai Baba image. Reuse it in later episodes (inpaint or img2img from it) so his appearance never drifts.

## Run an episode

```bash
cd Sai_Satcharitra/Episode_XX
~/ttsenv/bin/python src/voiceover.py && ~/ttsenv/bin/python src/align.py
~/ttsenv/bin/python src/music.py && ~/ttsenv/bin/python src/mix.py
~/sdenv/bin/python src/gen_images.py all --seeds 3        # then copy chosen seeds to <shot>.png
~/ttsenv/bin/python src/render.py --stills 4,14,24,35,50   # check frames first
~/ttsenv/bin/python src/render.py                           # full render
~/ttsenv/bin/python src/thumbnail.py
```

Environments: `~/ttsenv` (kokoro-onnx, faster-whisper, opencv-python-headless, scipy, soundfile, pillow) and `~/sdenv` (torch, diffusers, transformers, accelerate). Kokoro weights come from `onnx-community/Kokoro-82M-v1.0-ONNX` on HuggingFace (see `episode.json` → `tts.model_dir`).
