# Crimson Stack

A podcast / interview reel style for vertical video (1080x1920, 30 fps).
The speaker is cut out and placed on bold red and cream graphic backgrounds.
Captions are stacked one word (or short phrase) per line, and every line switches
between a heavy sans and a bold italic script. That mix is what gives the style its rhythm.

Use it for: talking-head clips, podcast cut-downs, interview snippets, "advice" reels.
Machine-readable tokens are in [`style.json`](style.json).
**Renderer:** `scripts/crimson_stack.py` makes the whole look automatically (see section 9).

---

## 1. Palette

| Token | Hex | Where it's used |
|---|---|---|
| `crimson` | `#C81D0C` | Main background, shapes, red caption text on cream |
| `cream` | `#FBF7ED` | Second background, rounded cards, white circle, stripes |
| `white` | `#FFFFFF` | Caption text on red or on the real room |
| `teal` | `#3FD0D4` | Accent caption word (sparingly, about 1 in 8 words) |
| `ink` | `#12100E` | Dimmed outro / end-card background |

Never more than **two** background colours in one shot (crimson + cream).

## 2. The set-up (how the speaker sits in the frame)

- **Cutout**: the speaker is segmented out of their real room and placed on a flat
  background. Edge is soft, with a thin **2 to 4 px light halo** (cream/white) around
  the silhouette. Not a hard sticker outline.
- **Framing**: chest up, body fills the **bottom 60 to 70 %** of the frame, head
  sits around **35 to 45 %** of frame height. The speaker is usually placed to the
  **left or centre**, leaving the top and right side free for captions.
- Captions **never cover the face**. They sit above the head or beside it, on the side
  the speaker is facing.
- **Mix in raw shots**: about every 3rd to 4th segment, cut back to the **real room
  footage** (no cutout) so it keeps a podcast feel. Captions continue on top in white.

## 3. Background layouts (rotate through these, one per sentence or idea)

Change layout on a **new sentence or new point**, not mid-phrase. Each layout holds 2 to 5 s.

| # | Name | Look |
|---|---|---|
| B1 | `red-card` | Solid crimson. A cream **rounded rectangle** (radius ~60 px) peeks in at the bottom edge behind the speaker. |
| B2 | `cream-card` | Solid cream at top, a crimson **rounded rectangle** fills the lower 75 % behind the speaker. Title text in crimson on the cream. |
| B3 | `red-sun` | Cream background, a big crimson **circle** (diameter ~80 % of width) behind the head, plus a crimson **diagonal wedge** in the lower right. |
| B4 | `white-sun` | Crimson background, a big cream/white **circle** behind the head. |
| B5 | `plain-red` | Solid crimson, nothing else. Speaker cutout only. |
| B6 | `plain-cream` | Solid cream, nothing else. Big crimson captions. |
| B7 | `stripes` | Crimson with thick cream **diagonal stripes** (about 35 degrees, ~250 px wide). Used for transitions and for a second speaker. |
| B8 | `blur-stripes` | Same as B7 but heavily **blurred** (gaussian ~40 px), no speaker. A text-only "statement" card. |
| B9 | `raw-room` | The original footage, no cutout. |
| B10 | `duotone` | A one-frame flash: the speaker in a **teal / cyan duotone** with a cream stripe wipe. Transition accent only. |

A good default order for a 30 to 40 s reel:
`B2 → B1 → B3 → B6 → B5 → B9 → B9 → B4 → B10 → B7 → B9 → B8 → B9 → outro`

## 4. Captions (the signature)

### Typefaces
- **Heavy sans**: a black-weight grotesk. Repo font: `fonts/ArchivoBlack-Regular.ttf`
  (Inter Black / Helvetica Black also fit).
- **Script**: a bold, upright-to-slightly-slanted brush script: **Lobster**
  (`fonts/Lobster-Regular.ttf`, OFL). Fallback: `fonts/PlayfairDisplay-Italic.ttf`.
- **Outline**: the heavy sans with **no fill and a 4 to 6 px stroke**. Used for a
  repeated word (e.g. `UPLOAD` / `UPLOAD` / `UPLOAD`) and for list markers (`A.` `2.`).

### Rules for picking a font per word
- **Key words** (nouns, verbs, names, the point of the sentence) → heavy sans,
  often ALL CAPS (`META`, `SOMEBODY`, `PAGE`, `ECOSYSTEM`).
- **Small / filler words** (is, that, when, the, to, of, your) → script.
- Alternate so that **no two lines in a row share a font** where possible.
- Heavy sans lines are **bigger** (about 1.4x the script size).
- An **opening title** (first 2 to 3 s) is huge heavy sans, 2 to 3 words, with a period:
  `Bali.` / `Upload`.

### Sizes (at 1080 px width)
| Role | Size |
|---|---|
| Opening title | 150 to 180 px |
| Heavy sans word | 70 to 90 px |
| Script word | 50 to 65 px |
| List marker (`A.`, `2.`) outline | 130 to 160 px |

### Layout
- Stack **one word or short phrase per line**, tight line spacing (~0.85x),
  lines may overlap slightly.
- **Right-aligned** in the top-right block (x from ~560 to 1030 px, y from ~80 px),
  or left-aligned top-left when the speaker faces left. Long phrases may centre.
- Keep a stack to **4 to 8 lines**, then clear and start a new stack.
- On red or the real room: text is **white**. On cream: text is **crimson**.
  One accent word in **teal** is allowed per stack.

### Animation (word-synced)
- Each word appears **exactly on its spoken timestamp** (use `scripts/words.py`).
- Entry: fades in from **25 % opacity to 100 %** over ~0.15 s, with a soft
  **blur-in** (6 px → 0) and a tiny **rise** (12 px). The newest word looks
  "ghosted" for a moment before it settles. No bounce.
- Words already on screen stay put. The whole stack clears on the next sentence or
  layout change (hard cut, no fade out).
- Optional: a heavy word can have a **letter-by-letter colour wipe**
  (e.g. `ECOSYSTEM` going grey → white across the letters).

## 5. Handle watermark

- Small Instagram glyph (~42 px, white outline) with the handle under it in a condensed
  caps font (~22 px), e.g. `@YOURHANDLE`.
- Sits near the **head height on the right**, or **lower left** on raw-room shots.
- About 85 % opacity. Always on screen.

## 6. Transitions

- Mostly **hard cuts** on the beat of a new sentence.
- Every 10 to 15 s use a **stripe wipe** (B7/B10): cream diagonal stripes slide across
  in ~0.3 s.
- A short **zoom punch** (1.0 → 1.08) on emphasised words is fine on raw-room shots.

## 7. Outro (last 2 to 3 s)

- Freeze or hold the last raw shot, darken it to ~35 % brightness (`ink` overlay),
  keep the last caption stack visible but **dimmed to ~40 %**.
- A large Instagram logo (~120 px) pops in at centre with the handle under it.
  The logo flicks between the white outline and the full-colour gradient a couple
  of times.

## 8. Quick checklist

- [ ] Speaker cut out with a soft light halo
- [ ] Layout changes each sentence, max 2 background colours
- [ ] Stacked captions, one word per line, sans and script alternating
- [ ] Each word pops in on its spoken time, ghosted then solid
- [ ] White text on red, crimson text on cream, one teal accent at most
- [ ] Face never covered
- [ ] Handle watermark on screen the whole time
- [ ] Dimmed outro with the Instagram logo and handle

## 9. Render it automatically

`scripts/crimson_stack.py` builds the whole reel from a raw talking-head video
(run `bash scripts/setup.sh` once first).

```bash
# 1. quick check frames (PNG), to look before the full render
.venv/bin/python scripts/crimson_stack.py my.mp4 check.png --handle @me --still 2,8,15

# 2. full render -> keeps your audio
.venv/bin/python scripts/crimson_stack.py my.mp4 my_crimson.mp4 --handle @me
```

The first run transcribes the words and saves **`my_crimson.json`** next to the video.
Edit it and re-render with `--plan my_crimson.json` to:
- fix a misheard word (`"t"`), or move it (`"s"` = second it appears),
- change a word's look: `"k"`: `title` / `sans` / `script` / `outline`, `"a": true` for teal,
- change a stack's background: `"layout"`: `red-card`, `cream-card`, `red-sun`,
  `white-sun`, `plain-red`, `plain-cream`, `stripes`, `blur-stripes`, `raw-room`.

Options: `--title "Bali.|Upload"` (custom opening title), `--no-title`,
`--layouts red-card,raw-room,...` (your own background order), `--hold 2.5`
(min seconds per background), `--max-words 6` (words per stack), `--no-outro`.
Wide (landscape) videos are centre-cropped to 9:16.

## 10. Several clips, mixed languages, a website walkthrough

```bash
# join clips, tighten long pauses, clean the voice (-14 LUFS), light picture clean-up
.venv/bin/python scripts/crimson_prep.py joined.mp4 part1.mp4 part2.mp4 --bad part1.mp4=28.33
# mixed-language speech (e.g. Telugu + English): caption with the exact script, timed to the audio
.venv/bin/python scripts/align_script.py script.txt joined.words.json captions.words.json
# render with the website recording: full screen first, then a split card with you in the corner
.venv/bin/python scripts/crimson_stack.py joined.mp4 out.mp4 --words captions.words.json \
    --prep joined.prep.json --web site.mp4 --web-start 25.3 --web-end 53.9 --clean --handle @me
```

- `--bad clip=second` keeps the audio after that point but hides the broken picture (the website
  plays full screen there).
- In the plan, `web.full` lists full-screen spans and `web.sync` pairs `[video second, website second]`
  so sections appear as you mention them. The whole recording always plays; nothing is skipped.
- `--clean`: no blur, no duotone flash, no blurred card. `plan.outro` sets `duration` and
  `caption_opacity`.
- `"captions": "low"` in the plan: when your face fills the frame, raw-shot captions go big and centred
  under the chin (white with a dark outline), the watermark moves to the top corner, and the outro logo
  sits at the bottom. The opening title then sits on a cream label at the bottom of the frame.
- Website only, no talking head during the walkthrough: set `web.full` to the whole window
  (`[[web.start, web.end]]`). The site fills the frame, captions wrap in 1-2 mixed-font lines under it,
  the handle sits at the very bottom, and stripe wipes separate it from the intro and closing.
