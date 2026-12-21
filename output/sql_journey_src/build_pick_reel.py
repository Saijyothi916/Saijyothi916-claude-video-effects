"""Collage -> zoom into a tile -> that reel plays full screen with voice -> back to collage -> next.
60 s, 1080x1920. Wall is wall2.mp4 (2160x3840)."""
import subprocess, os, sys
D = "/tmp/claude-0/s/061906079415/scratchpad/sql/"
SRC = "/tmp/claude-0/s/061906079415/scratchpad/src/"
F = "/home/user/Saijyothi916-claude-video-effects/fonts/"
GOLD = "0xFFD166"
OUT = sys.argv[1]
SEG = D + "seg/"; os.makedirs(SEG, exist_ok=True); os.makedirs(D + "txt", exist_ok=True)
OX, OY, PITCH, GAP = 80, 56, 288, 16
FPS = 30
ZT, PLAY, HOLD, INTRO = 0.8, 6.7, 1.7, 3.5

# (col, row, span, source clip)
PICKS = [(0, 1, 2, "15"), (5, 3, 2, "16"), (2, 5, 3, "14"), (0, 9, 2, "17"), (5, 10, 2, "18")]
HOLD_LINES = ["Few views. Kept going.", "Errors? Learned from them.", "Consistency beats talent.", "Small steps. Big results."]

def tf(name, text):
    p = D + "txt/" + name + ".txt"; open(p, "w").write(text); return p
def fade(a, b, f=0.3):
    return f"alpha='min(1,max(0,(t-{a})/{f}))*min(1,max(0,({b}-t)/{f}))'"
def run(args): subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)
ENC = ["-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30",
       "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
SIL = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]

def wall_clip(name, start, dur, vf_extra=""):
    vf = "scale=1080:1920" + (("," + vf_extra) if vf_extra else "")
    run(["-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", D + "wall2.mp4", *SIL, "-vf", vf,
         "-map", "0:v", "-map", "1:a", "-t", f"{dur:.3f}", *ENC, SEG + name])

def zoom_clip(name, start, c, r, span, inward):
    size = span * PITCH - GAP
    cx, cy = OX + c * PITCH + size / 2, OY + r * PITCH + size / 2
    Z = 2160 / size
    n = int(round(ZT * FPS)) - 1
    p = f"(on/{n})" if inward else f"(1-on/{n})"
    E = f"({p}*{p}*(3-2*{p}))"
    z = f"1+{Z - 1:.4f}*{E}"
    x = f"clip(1080+({cx}-1080)*{E}-iw/zoom/2,0,iw-iw/zoom)"
    y = f"clip(1920+({cy}-1920)*{E}-ih/zoom/2,0,ih-ih/zoom)"
    vf = f"zoompan=z='{z}':x='{x}':y='{y}':d=1:s=1080x1920:fps=30,setsar=1"
    vf += ",drawbox=x=0:y=0:w=1080:h=1920:color=white@0.85:t=fill:enable='gte(t,%.2f)'" % (ZT - 0.07) if inward else \
          ",drawbox=x=0:y=0:w=1080:h=1920:color=white@0.85:t=fill:enable='lt(t,0.07)'"
    run(["-ss", f"{start:.3f}", "-t", f"{ZT:.3f}", "-i", D + "wall2.mp4", *SIL, "-vf", vf,
         "-map", "0:v", "-map", "1:a", "-t", f"{ZT:.3f}", *ENC, SEG + name])

def play_clip(name, src, k):
    chip = (f"drawbox=x=60:y=150:w=330:h=64:color=black@0.5:t=fill,"
            f"drawtext=fontfile={F}SpaceMono-Bold.ttf:fontsize=30:fontcolor={GOLD}:x=84:y=166:textfile={tf(f'chip{k}', f'SQL PART {k + 1} / 5')}")
    vf = f"scale=1080:1920,setsar=1,{chip},fade=t=in:st=0:d=0.15:color=white"
    af = f"afade=t=in:d=0.08,afade=t=out:st={PLAY - 0.15}:d=0.15"
    run(["-ss", "0.5", "-t", f"{PLAY}", "-i", SRC + f"{src}.mp4", "-vf", vf, "-af", af,
         "-t", f"{PLAY}", *ENC, SEG + name])

segs = []
t = 0.0
# intro hook on the wall
hook = (f"drawbox=x=0:y=760:w=1080:h=400:color=black@0.6:t=fill,"
        f"drawtext=fontfile={F}Anton-Regular.ttf:textfile={tf('h1', 'NOBODY WAS WATCHING.')}:fontsize=100:fontcolor=white:x=(w-tw)/2:y=810:{fade(0.1, 3.6)},"
        f"drawtext=fontfile={F}PlayfairDisplay-Italic.ttf:textfile={tf('h2', 'I kept posting SQL anyway.')}:fontsize=76:fontcolor={GOLD}:x=(w-tw)/2:y=975:{fade(0.6, 3.6)}")
wall_clip("00_intro.mp4", t, INTRO, hook); segs.append("00_intro.mp4"); t += INTRO
for k, (c, r, s, src) in enumerate(PICKS):
    zoom_clip(f"{k + 1}a_zin.mp4", t, c, r, s, True); segs.append(f"{k + 1}a_zin.mp4"); t += ZT
    play_clip(f"{k + 1}b_play.mp4", src, k); segs.append(f"{k + 1}b_play.mp4"); t += PLAY
    zoom_clip(f"{k + 1}c_zout.mp4", t, c, r, s, False); segs.append(f"{k + 1}c_zout.mp4"); t += ZT
    if k < len(HOLD_LINES):
        line = (f"drawbox=x=0:y=850:w=1080:h=220:color=black@0.6:t=fill,"
                f"drawtext=fontfile={F}Anton-Regular.ttf:textfile={tf(f'hold{k}', HOLD_LINES[k].upper())}:fontsize=88:fontcolor=white:x=(w-tw)/2:y=900:{fade(0.0, HOLD + 0.2, 0.2)}")
        wall_clip(f"{k + 1}d_hold.mp4", t, HOLD, line); segs.append(f"{k + 1}d_hold.mp4"); t += HOLD
END = 60 - t
end = (f"drawbox=x=0:y=0:w=1080:h=1920:color=0x0A0E1C@0.75:t=fill,"
       f"drawtext=fontfile={F}PlayfairDisplay.ttf:textfile={tf('e1', 'Still learning SQL.')}:fontsize=100:fontcolor=white:x=(w-tw)/2:y=660:{fade(0.3, 99)},"
       f"drawtext=fontfile={F}PlayfairDisplay-Italic.ttf:textfile={tf('e2', 'Still growing.')}:fontsize=100:fontcolor={GOLD}:x=(w-tw)/2:y=790:{fade(1.0, 99)},"
       f"drawtext=fontfile={F}Anton-Regular.ttf:textfile={tf('e3', 'YOUR DATA JOURNEY STARTS TODAY')}:fontsize=64:fontcolor=white:x=(w-tw)/2:y=975:{fade(1.8, 99)},"
       f"drawbox=x=250:y=1130:w=580:h=100:color=0xFFD166@1:t=fill:enable='gte(t,2.6)',"
       f"drawtext=fontfile={F}ArchivoBlack-Regular.ttf:textfile={tf('e4', 'Follow Jyo.analytics')}:fontsize=42:fontcolor=0x0A0E1C:x=(w-tw)/2:y=1156:enable='gte(t,2.6)'")
wall_clip("99_end.mp4", t, END, end); segs.append("99_end.mp4")

open(D + "pick_list.txt", "w").write("".join(f"file '{SEG}{s}'\n" for s in segs))
run(["-f", "concat", "-safe", "0", "-i", D + "pick_list.txt", "-c", "copy", D + "pick_voice.mp4"])

# music: full on the wall, ducked under the reels' own voices
plays, tt = [], INTRO
for k in range(5):
    tt += ZT; plays.append((tt, tt + PLAY)); tt += PLAY + ZT + (HOLD if k < 4 else 0)
duck = "+".join(f"between(t,{a - 0.1:.2f},{b + 0.1:.2f})" for a, b in plays)
fc = (f"[1:a]volume='if({duck},0.16,1)':eval=frame[m];"
      f"[0:a][m]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95[a]")
run(["-i", D + "pick_voice.mp4", "-i", D + "song_sql.wav", "-filter_complex", fc, "-map", "0:v", "-map", "[a]",
     "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", "60", "-movflags", "+faststart", OUT])
print("timeline end", t + END, "plays", plays)
