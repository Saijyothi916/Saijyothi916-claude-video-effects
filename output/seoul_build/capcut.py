"""CapCut-style edit: a different transition on every cut + zoom punch, shake,
white flash and RGB-split glitch hits on the cuts. Reuses segments and mix.wav."""
import subprocess, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from build2 import CLIPS, SEG, XF, B

Ls = [c[2] for c in CLIPS]
offs = np.concatenate([[0], np.cumsum(Ls)[:-1]])
TOTAL = sum(Ls) + XF

TR = {1: "fadewhite", 2: "smoothleft", 3: "zoomin", 4: "hblur", 5: "smoothup", 6: "circleopen",
      7: "slideleft", 8: "radial", 9: "zoomin", 10: "squeezeh", 11: "pixelize", 12: "smoothright",
      13: "hrwind", 14: "zoomin", 15: "coverleft", 16: "diagtl", 17: "smoothleft", 18: "slideup",
      19: "hblur", 20: "fadeblack", 21: "zoomin", 22: "circleclose", 23: "fadewhite", 24: "smoothdown",
      25: "radial", 26: "zoomin", 27: "squeezev", 28: "hblur", 29: "pixelize", 30: "smoothleft",
      31: "zoomin", 32: "fadeblack"}

cut = {i: offs[i] + XF for i in range(1, len(CLIPS))}           # moment the new shot is fully in
PUNCH = [i for i in cut if TR[i] not in ("zoomin", "fadeblack")]  # zoom pop on these
FLASH = [1, 7, 12, 17, 23, 28]                                    # white flash hits
GLITCH = [4, 11, 13, 19, 22, 29]                                  # RGB split hits
SHAKE = [1, 12, 21, 23, 26]                                       # camera shake on big hits

def g(T, k): return f"if(gte(it,{T:.3f}),exp(-(it-{T:.3f})*{k}),0)"

z = "1+" + "+".join(f"0.10*{g(cut[i], 9)}" for i in PUNCH) + "+0.015"
sx = "+".join(f"22*sin(it*83)*{g(cut[i], 7)}" for i in SHAKE)
sy = "+".join(f"18*cos(it*71)*{g(cut[i], 7)}" for i in SHAKE)
bright = "+".join(f"0.45*exp(-abs(t-{cut[i]-XF/2:.3f})*22)" for i in FLASH)
glitch_en = "+".join(f"between(t,{cut[i]-0.06:.3f},{cut[i]+0.14:.3f})" for i in GLITCH)

inputs = []
for i in range(len(CLIPS)): inputs += ["-i", f"{SEG}/{i:02d}.mp4"]
inputs += ["-i", f"{B}/mix.wav"]
fc = []; prev = "[0:v]"
for i in range(1, len(CLIPS)):
    fc.append(f"{prev}[{i}:v]xfade=transition={TR[i]}:duration={XF}:offset={offs[i]:.3f}[x{i}]"); prev = f"[x{i}]"
fc.append(
    f"{prev}zoompan=z='{z}':x='iw/2-(iw/zoom/2)+({sx})':y='ih/2-(ih/zoom/2)+({sy})':d=1:s=1080x1920:fps=30,"
    f"eq=brightness='{bright}':eval=frame,"
    f"rgbashift=rh=16:bh=-16:rv=4:bv=-4:enable='{glitch_en}',"
    f"fade=t=in:st=0:d=0.3,fade=t=out:st={TOTAL-1.0:.3f}:d=1.0,format=yuv420p[v]")
fc.append(f"[{len(CLIPS)}:a]loudnorm=I=-14:TP=-1.5:LRA=11[a]")
script = f"{B}/capcut_fc.txt"; open(script, "w").write(";\n".join(fc))
out = sys.argv[1] if len(sys.argv) > 1 else f"{B}/seoul_capcut.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex_script", script, "-map", "[v]", "-map", "[a]",
    "-c:v", "libx264", "-preset", "slow", "-b:v", "11M", "-maxrate", "15M", "-bufsize", "22M", "-profile:v", "high",
    "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
    "-t", f"{TOTAL:.3f}", out], check=True)
print("done", out, TOTAL)
