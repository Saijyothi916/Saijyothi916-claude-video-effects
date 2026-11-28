# Jyo.analytics: "Digital Marketing నేర్చుకుంటే Sales వస్తాయా?" Reel edit

This folder holds a creator-style edit of the original talking-head recording. The original footage plays underneath from the first frame to the last. Every graphic sits on top of it and stays off the face.

**Output:** `output/Jyo_DigitalMarketing_Reel_1080x1920.mp4` (9:16, 1080×1920, H.264 + AAC, 30 fps, about 43 s)

## What was done
| Time | Voice-over | On screen (over the live video) |
|---|---|---|
| 0.0–3.3 | Digital Marketing నేర్చుకుంటే … Sales వస్తాయా? | WhatsApp chat beside you; the question types in word by word with the speech; slow push-in |
| 3.3–5.0 | చాలామందికి ఇదే doubt ఉంటుంది! | Paper-cut question marks, a DOUBT? tag and a 🤔 sticker; punch-in + flash transition |
| 5.4–9.3 | … Instagram Posts పెట్టడం, Reels చేయడం కాదు | Instagram / Posts / Reels paper icon tiles, floating hearts |
| 9.6–12.0 | సరైన Customers ని గుర్తించడం | Target with orbiting audience icons, "Target Customers" label |
| 12.4–14.3 | నచ్చే Content create చేయడం | Content / Videos / Stories tiles, 😍 ✍️ stickers |
| 14.7–16.7 | SEO ద్వారా Visibility పెంచడం | Google search bar types "digital marketing near me", #1 result card |
| 17.1–19.7 | Ads ద్వారా … Reach | Meta Ads sponsored-post card, reach counter climbing |
| 20.1–22.4 | Enquiries ని Customers గా Convert | "New Enquiry" notification flips into "New Customer!" with confetti and a ding |
| 22.9–25.3 | ఇవన్నీ ఒక proper strategy తో చేయాలి | PROPER STRATEGY hub with dashed links to Content / SEO / Ads / Leads (links run behind you) |
| 25.7–30.0 | … Sales guarantee కాదు | గుర్తుంచుకోండి! tag, then **LEARNING ≠ SALES** + "NO GUARANTEE" stamp |
| 30.2–33.3 | … apply చేస్తున్నారన్నదే ముఖ్యం | **RIGHT STRATEGY + RIGHT EXECUTION = BUSINESS GROWTH** paper strips, growth chart |
| 33.7–38.1 | మీ Business కి … తెలుసుకోవాలనుకుంటున్నారా? | "మీ Business కి ఎలా?" tag with 🏪 📈 💡 🚀 stickers |
| 38.4–41.0 | Comment చేయండి GROWTH · I will send you the template | Instagram comment box types GROWTH and posts it; FREE TEMPLATE tag |
| 41.0–43.1 | (end) | Jyo.analytics card with your own face as the avatar, Follow → Following tap |

Throughout the reel:
- **Colour and quality:** light denoise, sharpening, gentle contrast, lifted shadows, a little more colour, warmer skin and a subtly deeper background so you stand out. Skin texture is kept.
- **Telugu captions:** paper-cutout captions in accurate Telugu Unicode (Noto Sans Telugu, shaped with HarfBuzz/Raqm), synced to each spoken phrase and placed on the chest area, never on the face. Key words (Sales, SEO, Ads, strategy, GROWTH…) sit on yellow paper.
- **Audio:** the original voice is kept, with a high-pass, light compression and normalisation to -14 LUFS. Underneath runs a soft original lo-fi bed (synthesised, so it's royalty-free) that ducks under the voice, plus pops, whooshes, typing ticks and dings.

## Rebuild
```
python build_timeline.py                        # captions, overlays, camera, sound cues -> timeline.json
../../.venv/bin/python reel.py timeline.json IN.mp4 video.mp4       # add --still 3,12.5 for check frames
../../.venv/bin/python audio.py timeline.json 43.11 music.wav sfx.wav
bash mix.sh IN.mp4 video.mp4 music.wav sfx.wav output/Jyo_DigitalMarketing_Reel_1080x1920.mp4
```
`reel.py` reuses the skill's face tracking, segmentation and compositing from `scripts/fx.py`.

## Cover / thumbnail
`output/Jyo_Reel_Cover_1080x1920.jpg`: the frame at 9.6 s as a paper-sticker cut-out with the full hook line (అక్కా… Digital Marketing నేర్చుకుంటే నిజంగానే నా Business కి SALES వస్తాయా?). Title, face and handle sit in the centre 1080x1440, so the profile-grid crop keeps them. Rebuild: `../../.venv/bin/python thumb.py IN.mp4 9.6 output/Jyo_Reel_Cover_1080x1920.jpg`
