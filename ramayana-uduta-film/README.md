# చిన్న ఉడుత… గొప్ప భక్తి — Telugu AI short film

## Status

| Deliverable | File | State |
|---|---|---|
| Telugu voice-over (exact script, female voice) | `audio/voiceover_telugu.wav` / `.mp3` | ✅ done, 2:33 timeline |
| Narration + music mix | `audio/chinna_uduta_narration_with_music.mp3` | ✅ done |
| Telugu SRT (synced to the voice) | `audio/chinna_uduta_telugu.srt` | ✅ done |
| Styled burn-in captions (white, gold key words) | `audio/captions.ass` | ✅ done |
| Original music bed (tanpura, string pad, flute motif) | `audio/music_bed.wav` | ✅ done |
| AI animated clips (12 needed) | `clips/` | ⚠️ 1 of 12 (clip 10, blessing) |
| Finished sample with voice, music, captions | `sample_scene5_blessing.mp4` | ✅ 20 s, 1080p |
| Final MP4 | `chinna_uduta_goppa_bhakti.mp4` | ⏳ needs the other 11 clips |
| Thumbnail | `thumbnail.png` | ✅ (supplied) |

Canva's AI video limit on the current plan ran out after one clip, so clips 1–9, 11 and 12 still need generating.
Their prompts are in `SHOT_PLAN.md`; the character references are in `refs/`.

## Finishing the film

1. Generate the 11 missing clips (Canva paid plan, Kling, Veo, Runway, etc.), 16:9, about 13–15 s each.
2. Save them as `clips/clip01_<anything>.mp4` … `clips/clip12_<anything>.mp4`.
3. Run `python3 tools/assemble.py` (needs ffmpeg). It times every clip to its narration window and joins
   the clips with dissolves. It also burns in the captions, adds the mix and writes `chinna_uduta_goppa_bhakti.mp4` (1920×1080).
   `--draft` renders faster for a check.

Rebuilding the audio: `tools/syspin_tts.py` (voice) → `ffmpeg atempo=0.94` → `tools/build_audio.py` (timeline, SRT,
captions, music). See the commands in the git history.

## Credits

- Voice: SYSPIN Telugu Female VITS model (IISc / SYSPIN, CC-BY-4.0). Add to the YouTube description:
  "Telugu voice: SYSPIN Telugu TTS (IISc), CC BY 4.0".
- Fonts: Noto Sans Telugu, Ramabhadra (SIL Open Font License).
- Music: original, generated in code for this film.
- Video clip 10: generated with Canva AI (H3 Max) from the supplied character art.
