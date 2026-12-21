"""Zoom-out reveal of the SQL collage wall + motivational lines + music -> 1080x1920, 60 s."""
import subprocess, os, sys
D = "/tmp/claude-0/s/061906079415/scratchpad/sql/"
F = "/home/user/Saijyothi916-claude-video-effects/fonts/"
OUT = sys.argv[1]
os.makedirs(D + "txt", exist_ok=True)
GOLD = "0xFFD166"

LINES = [  # start, end, big line, second line, second-line font
    (6.0, 11.6, "I STARTED WITH", "SELECT * FROM zero;", "SpaceMono-Bold.ttf"),
    (12.0, 17.6, "CONFUSING JOINS.", "Errors. Few views.", "PlayfairDisplay-Italic.ttf"),
    (18.0, 23.6, "BUT I DIDN'T QUIT.", "I pressed record again.", "PlayfairDisplay-Italic.ttf"),
    (24.0, 29.8, "EVERY REEL. EVERY QUERY.", "a little better than yesterday", "PlayfairDisplay-Italic.ttf"),
    (30.0, 35.6, "CONSISTENCY", "beats talent.", "PlayfairDisplay-Italic.ttf"),
    (36.0, 41.6, "SMALL STEPS EVERY DAY", "become big results.", "PlayfairDisplay-Italic.ttf"),
    (42.0, 47.6, "DON'T WAIT TO BE PERFECT.", "Start. Then improve.", "PlayfairDisplay-Italic.ttf"),
    (48.0, 53.8, "YOUR DATA JOURNEY", "starts today.", "PlayfairDisplay-Italic.ttf"),
]

def tf(name, text):
    p = D + "txt/" + name + ".txt"
    open(p, "w").write(text)
    return p

def fade(a, b, f=0.35):
    return f"alpha='min(1,max(0,(t-{a})/{f}))*min(1,max(0,({b}-t)/{f}))':enable='between(t,{a},{b})'"

zoom = ("st(0,clip((on/30-1)/5,0,1));st(1,ld(0)*ld(0)*(3-2*ld(0)));"
        "if(lt(on/30,6),1+1.5*(1-ld(1)),1+0.07*(on/30-6)/48+0.09*gte(on,900)*exp(-(on/30-30)*5))")
v = [f"[0:v]zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30,setsar=1"]

# opening title over the zoom-out
v.append("drawbox=x=0:y=230:w=1080:h=300:color=black@0.55:t=fill:enable='between(t,1.2,5.8)'")
v.append(f"drawtext=fontfile={F}Anton-Regular.ttf:textfile={tf('title','MY SQL JOURNEY')}:fontsize=140:fontcolor=white:x=(w-tw)/2:y=262:{fade(1.4, 5.8)}")
v.append(f"drawtext=fontfile={F}SpaceMono-Bold.ttf:textfile={tf('sub','JYO ANALYTICS  ·  ONE QUERY AT A TIME')}:fontsize=32:fontcolor={GOLD}:x=(w-tw)/2:y=455:{fade(1.8, 5.8)}")

# motivational lines on a soft band
v.append("drawbox=x=0:y=770:w=1080:h=380:color=black@0.55:t=fill:enable='between(t,5.8,54)'")
for i, (a, b, l1, l2, f2) in enumerate(LINES):
    big = 150 if l1 == "CONSISTENCY" else 92
    v.append(f"drawtext=fontfile={F}Anton-Regular.ttf:textfile={tf(f'l{i}a', l1)}:fontsize={big}:fontcolor=white:x=(w-tw)/2:y={815 if big == 92 else 790}:{fade(a, b)}")
    size2 = 62 if "SpaceMono" in f2 else 80
    v.append(f"drawtext=fontfile={F}{f2}:textfile={tf(f'l{i}b', l2)}:fontsize={size2}:fontcolor={GOLD}:x=(w-tw)/2:y={975 if big == 92 else 990}:{fade(a + 0.4, b)}")

# drop flash at 30 s
v.append("drawbox=x=0:y=0:w=1080:h=1920:color=white@0.7:t=fill:enable='between(t,30,30.1)'")
# end card
v.append("drawbox=x=0:y=0:w=1080:h=1920:color=0x0A0E1C@0.72:t=fill:enable='gte(t,54)'")
v.append(f"drawtext=fontfile={F}PlayfairDisplay.ttf:textfile={tf('e1','Still learning SQL.')}:fontsize=100:fontcolor=white:x=(w-tw)/2:y=700:{fade(54.3, 60.5)}")
v.append(f"drawtext=fontfile={F}PlayfairDisplay-Italic.ttf:textfile={tf('e2','Still growing.')}:fontsize=100:fontcolor={GOLD}:x=(w-tw)/2:y=830:{fade(55.0, 60.5)}")
v.append(f"drawtext=fontfile={F}Inter.ttf:textfile={tf('e3','Your journey can start today too')}:fontsize=42:fontcolor=white:x=(w-tw)/2:y=1010:{fade(55.7, 60.5)}")
v.append("drawbox=x=250:y=1150:w=580:h=100:color=0xFFD166@1:t=fill:enable='gte(t,56.4)'")
v.append(f"drawtext=fontfile={F}ArchivoBlack-Regular.ttf:textfile={tf('e4','Follow Jyo.analytics')}:fontsize=42:fontcolor=0x0A0E1C:x=(w-tw)/2:y=1176:enable='gte(t,56.4)'")
v.append("format=yuv420p[v]")

cmd = ["ffmpeg", "-v", "error", "-y", "-i", D + "wall.mp4", "-i", D + "song_sql.wav",
       "-filter_complex", ",".join(v), "-map", "[v]", "-map", "1:a", "-t", "60",
       "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT]
subprocess.run(cmd, check=True)
