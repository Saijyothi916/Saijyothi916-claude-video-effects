# Revision plan: real character animation + conversational Telugu (DRAFT, awaiting approval)

Nothing in the current film or its assets has been changed. The new script is `narration_v2_draft.txt`
(32 lines, about 2:40 at a slow storytelling pace); the approved `narration.txt` is untouched.

## 1. What the current film actually contains

| Time | Scene | What it is |
|---|---|---|
| 1:40–2:01 | Rama blesses the squirrel (`clips/clip10_blessing_bluehand.mp4`) | **Real AI character animation** |
| everything else (about 2:12) | 21 shots from the storyboard panels | **Still images** with camera moves, parallax and effects. **Not character animation.** |

## 2. Why real animation can't be generated in this session

- Canva AI video: used up (and you asked not to use it).
- Figma Weave: not linked, and it uses paid credits.
- Running an open-source video model here: this container has **no GPU** (4 CPU cores, 15 GB RAM).
  Free image-to-video models (LTX-Video, Wan 2.x, FramePack, CogVideoX) need a GPU with roughly 8–24 GB of memory.
  On this CPU one 5-second clip would take many hours, if it fits in memory at all.

## 3. Free ways to get real animation (you choose)

| Option | Cost | Quality / consistency | Notes |
|---|---|---|---|
| **A. Free Google Colab GPU + open model** (FramePack or LTX-Video, image-to-video) | Free (Google account) | Good; starts from our own frames, so characters stay consistent | I prepare a ready-to-run notebook, the 18 start images and all prompts; you press Run in Colab (about 3–8 min per clip on the free T4). Clips have no watermark; the open models allow commercial use. |
| **B. Free daily credits on hosted tools** (Kling AI, Hailuo AI, Vidu, PixVerse) | Free credits each day | Usually the best motion | Free tiers usually add a watermark and some forbid commercial use. About 18 clips × 5 s means spreading generations over several days. |
| **C. Hugging Face Spaces** (free ZeroGPU demos of Wan / LTX / FramePack) | Free with an HF account | Good | Daily GPU-minute limits; queues can be long. |

Whichever you use, put the clips in `clips/` with the names below and I assemble the film, captions, voice, music and SFX.

## 4. Scene-wise animation plan (start image → motion prompt)

Each clip: 16:9, 5–10 s, image-to-video from the listed start frame so faces and costumes match the references.
Rama: blue skin everywhere including both hands; Hanuman: same crown, ornaments, gada; squirrel: brown fur, three pale stripes.

| Clip | Narration lines | Start frame | Motion to generate | Covers required animation |
|---|---|---|---|---|
| v01_ocean | 1–4 | `panels_hd/p05_setu` (top) | Endless ocean at sunrise, waves rolling continuously, slow aerial glide toward far Lanka | 1 |
| v02_rama_shore | 3–5 | `panels_hd/p01_rama` | Rama on the shore lifts his gaze to the sea, breeze moving hair and silk | – |
| v03_army_gathers | 6 | `panels_hd/p04_army` | Vanara army streaming across the beach, flags waving | 3 |
| v04_hanuman_lifts | 7–8 | `panels_hd/p02_hanuman` | Hanuman bends, lifts a huge boulder onto his shoulder, walks toward the sea | 2 |
| v05_stones_splash | 8 | `panels_hd/p10_vanaras` | Vanaras run and heave stones into the sea; big splashes | 3, 4 |
| v06_bridge_grows | 9 | `panels_hd/p05_setu` | Stones dropping into place, the causeway growing, surf breaking on it | 1, 4 |
| v07_squirrel_watches | 10–11 | `panels_hd/p03_squirrel` | Squirrel on a rock, ears twitching, watching, paws joined | – |
| v08_squirrel_runs_beach | 12–14 | `panels_hd/p03_squirrel` | Squirrel turns and runs down the rocks toward the beach | 5 |
| v09_squirrel_water | 15 | `panels_hd/p07_splash` | Squirrel dashes into shallow water, splashing, fur soaking | 6 |
| v10_squirrel_sand_roll | 16 | `panels_hd/p08_sandroll` | Squirrel rolls in wet sand, sand clinging to its fur | 7, 8 |
| v11_squirrel_shakes | 17 | `panels_hd/p09_sandrocks` | Squirrel runs onto the bridge stones and shakes, sand falling into the gaps | 9 |
| v12_repeat_montage | 18–19 | v09–v11 start frames | Quick repeat: water, sand, bridge (reuse parts of v09–v11) | 6–9 |
| v13_vanaras_laugh | 20–22 | `panels_hd/p10_vanaras` | Vanaras pause, look down, some laugh; squirrel keeps working | – |
| v14_hanuman_notices | 23 | `panels_hd/p02_hanuman` | Hanuman turns his head, looks down at the squirrel, gentle surprised smile | 10 |
| v15_rama_turns | 24 | `panels_hd/p06_blessing` | Rama turns toward the squirrel and smiles | 11 |
| **clip10 (existing)** | 25–27 | already done | Rama reaches out, strokes the squirrel's back; squirrel closes its eyes; Hanuman joins his palms | **12, 13, 14** (kept, not regenerated) |
| v16_message | 28–30 | `panels_hd/p06_blessing` | Slow camera around Rama, Hanuman and the squirrel, warm light | – |
| v17_sunset_end | 31–32 | `panels_hd/p12_sunset` | Rama, Hanuman, squirrel on the rocks at sunset, waves moving, slow pull back | 1 |

## 5. Narrator

The draft is written for a mature male storyteller. Choices:
- **Your own voice:** you confirmed the reel clip is your voice. I can try free voice cloning (remove the music with Demucs, then clone with F5-TTS Telugu, CC-BY-SA-4.0). I need the exact Telugu words spoken in the 33-second clip. A clean 15–30 s recording of you reading a few lines, without music, would clone much better.
- **Your own reading:** you record the new script yourself; that's the most natural result.
- **Voice C** (Indic Tiny TTS male), as in the current film.

## 6. After approval

1. Lock the script; regenerate the narration with the chosen voice; build new captions/SRT from the approved text.
2. Generate the clips via the option you pick (A, B or C).
3. Assemble, mix and run the same quality checks. Any shot still made from a still image is labelled as such in the README.
