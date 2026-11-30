# చిన్న ఉడుత… గొప్ప భక్తి — Telugu devotional short film

**Final film:** `chinna_uduta_goppa_bhakti.mp4`: 2:33, 1920×1080, 30 fps, H.264 + AAC, male Telugu narration,
burned-in Telugu captions. It's about 228 MB, so it is **not in git** (GitHub's limit is 100 MB per file).
Rebuild it with the commands below, or use the copy that was delivered in the chat.

## What is real AI video and what is image animation

| Time | Scene | Visual source | Type |
|---|---|---|---|
| 0:00–0:22 | 1. Rama decides; the ocean; the army is ready | Rama, ocean/Lanka and vanara army panels | Image animation |
| 0:22–0:42 | 2. Hanuman and the vanaras build Ram Setu | Hanuman, vanaras with boulders, bridge, squirrel panels | Image animation |
| 0:42–1:21 | 3. The squirrel's decision; water, sand and stones | Squirrel, splash, sand-roll and sand-on-rocks panels | Image animation |
| 1:21–1:40 | 4. The vanaras wonder; the squirrel keeps going; Hanuman notices | Vanaras, squirrel, Hanuman panels | Image animation |
| **1:40–2:01** | **5. Rama blesses the squirrel** | **`clips/clip10_blessing_bluehand.mp4`** | **Real AI character animation** (Canva H3 Max, slowed to 0.7× with motion interpolation) |
| 2:01–2:33 | 6. The message; sunset ending | Blessing still, squirrel, sunset panels | Image animation |

**Image animation** means 2.5D camera work on still art: eased camera moves, depth parallax, rippling water with glints,
drifting sky, light rays, dust, sand, splash particles and camera shake. **The characters do not move their bodies
in these shots.** Only scene 5 (about 21 s) has true character animation.

## Files

| Asset | File |
|---|---|
| Male Telugu narration, voice C: Indic Tiny TTS (exact approved script, fitted to the caption timing) | `audio/voiceover_telugu_male.wav` / `.mp3` |
| Earlier male narration, SYSPIN (kept as backup) | `audio/voiceover_telugu_male_syspin.*`, `audio/final_mix_male_syspin.wav` |
| Final mix (male voice + music + SFX) | `audio/final_mix_male.wav` |
| Telugu SRT (unchanged) and burned-in caption styling | `audio/chinna_uduta_telugu.srt`, `audio/captions.ass` |
| Music (unchanged) and new sound effects | `audio/music_bed.wav`, `audio/sfx_bed.wav` |
| AI clip, original and with Rama's hand corrected to blue | `clips/clip10_blessing.mp4`, `clips/clip10_blessing_bluehand.mp4` |
| Storyboard sheet, its 12 panels, ×4 upscaled panels | `source/storyboard_sheet.png`, `panels/`, `panels_hd/` |
| Earlier female narration, mix and 20 s sample (kept) | `audio/voiceover_telugu.*`, `audio/final_mix.wav`, `sample_scene5_blessing.mp4` |

## Rebuilding

Needs ffmpeg and a Python with numpy, scipy, soundfile, opencv-python-headless, torch and spandrel.

1. Male voice (C): `python tools/tinytts_tts.py <indic-tiny-tts-telugu dir> narration.txt <sentences dir>`,
   then `python tools/fit_male_voice.py <sentences dir> male_raw.wav 1.0` (each sentence fitted to its caption slot, natural pitch).
   The SYSPIN alternative is `tools/syspin_tts.py ... te_male_vits_30hrs.pt`, fitted with the default pitch. After either,
   then `ffmpeg -i male_raw.wav -af loudnorm=I=-16:TP=-1.5:LRA=9 -ar 48000 audio/voiceover_telugu_male.wav`.
2. Blue hand fix: `python tools/fix_rama_hand.py clips/clip10_blessing.mp4 clips/clip10_blessing_bluehand.mp4`.
3. Upscale the panels: `python tools/upscale_panels.py RealESRGAN_x4.pth panels panels_hd`.
4. Animate the still-image shots: `python tools/animate_scenes.py` (add `--preview` for quick check frames).
5. Sound effects: `python tools/build_sfx.py audio/sfx_bed.wav`.
6. Assemble: `python tools/assemble_final.py`. After an audio-only change, `python tools/assemble_final.py --audio-only`.
7. Check: `python tools/qc.py`. It checks format, black frames, frozen shots, all 28 sentences and caption sync,
   decodes the whole file, and writes contact sheets to `build/`.

## Credits (add to the YouTube description)

- Telugu voice: Indic Tiny TTS Telugu by Sulabh Katiyar (sulabhkatiyar/indic-tiny-tts-telugu), trained on AI4Bharat Rasa, CC BY 4.0.
- Image upscaling: Real-ESRGAN.
- Fonts: Noto Sans Telugu, Ramabhadra (SIL Open Font License).
- Music and sound effects: original, generated in code for this film.
- Scene 5 video: generated with Canva AI from the supplied character art.
