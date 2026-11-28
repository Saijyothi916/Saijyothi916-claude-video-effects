# jyo.analyst0.1 – "What is a Database?" Instagram Reel

Final: `output/jyo_analyst0.1_Database_Reel.mp4` (H.264 High, 1080×1920, 30 fps, AAC 48 kHz, 38.9 s, -14.8 LUFS)
Captions (SRT, from the script): `output/jyo_analyst0.1_Database_Reel_captions.srt`
Original recording (untouched): `source/VID_20261127_163825_301.mp4`

Rebuild: `python gfx.py && python build.py all` (repo `.venv`, ffmpeg 6.1 with libass).

- `edit.py` – script (verbatim), cut list, caption phrases, behind-the-head keywords, cards, sound cues
- `gfx.py` – draws the static PNG artwork (cards, icons, end card)
- `build.py` – FFmpeg: cut + grade, voice cleanup, synthesised music/SFX + mix, matte compositing,
  libass captions (complex Telugu shaping), end card, export, verification
