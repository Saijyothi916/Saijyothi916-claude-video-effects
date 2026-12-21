"""Collage wall 2160x3840: 7x13 grid of playing video tiles, a few big tiles, off-white mat."""
import subprocess, random, sys
P = "/tmp/claude-0/s/061906079415/scratchpad/sql/proxy/"
OUT = sys.argv[1]
COLS, ROWS, CELL, GAP = 7, 13, 272, 16
PITCH = CELL + GAP
SRCS = ["14", "15", "16", "17", "18", "raw"]
random.seed(4)

big = {(2, 5): 3, (0, 1): 2, (5, 3): 2, (0, 9): 2, (5, 10): 2}   # (col,row): span
taken = set()
tiles = []
for (c, r), s in big.items():
    for dc in range(s):
        for dr in range(s): taken.add((c + dc, r + dr))
for (c, r), s in big.items():
    tiles.append((c, r, s))
for r in range(ROWS):
    for c in range(COLS):
        if (c, r) not in taken: tiles.append((c, r, 1))

args, filt, layout = [], [], []
for i, (c, r, s) in enumerate(tiles):
    src = SRCS[i % len(SRCS)] if s == 1 else SRCS[i]
    off = random.uniform(0, 8)
    size = s * PITCH - GAP
    if s == 1:
        args += ["-ss", f"{off:.2f}", "-i", P + f"sq_{src}.mp4"]
        filt.append(f"[{i}:v]trim=0:60,setpts=PTS-STARTPTS,format=yuv420p[t{i}]")
    else:
        args += ["-ss", f"{off:.2f}", "-i", P + f"full_{src}.mp4"]
        filt.append(f"[{i}:v]trim=0:60,setpts=PTS-STARTPTS,crop=1080:1080:0:200,scale={size}:{size},format=yuv420p[t{i}]")
    if s > 1: print("BIG", i, c, r, s, src, round(off, 2))
    layout.append(f"{c * PITCH}_{r * PITCH}")
n = len(tiles)
W, H = COLS * PITCH - GAP, ROWS * PITCH - GAP
filt.append("".join(f"[t{i}]" for i in range(n)) +
            f"xstack=inputs={n}:layout={'|'.join(layout)}:fill=0xF4F0E8,pad=2160:3840:(ow-iw)/2:(oh-ih)/2:color=0xF4F0E8,fps=30[v]")
cmd = ["ffmpeg", "-v", "error", "-y", *args, "-filter_complex", ";".join(filt), "-map", "[v]", "-t", "60",
       "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", OUT]
print(n, "tiles; grid", W, "x", H)
subprocess.run(cmd, check=True)
