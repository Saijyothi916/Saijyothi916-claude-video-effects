import subprocess, json
SEG=[(0.06,5.56),(5.81,10.15),(10.46,13.00),(13.25,16.50),(16.91,18.00),(18.37,20.23),(20.47,21.92),
     (22.18,25.06),(25.42,27.49),(27.95,30.86),(31.09,34.06),(34.50,37.65),(37.90,40.48),(40.80,43.23)]
GRADE=("hqdn3d=1.2:1.2:4:4,"
       "eq=contrast=1.07:brightness=0.012:saturation=1.0:gamma=0.99,"
       "colorbalance=rs=-0.015:bs=0.012:gm=-0.005,"
       "vibrance=intensity=0.05,"
       "curves=master='0/0.02 0.25/0.23 0.5/0.5 0.78/0.81 1/0.98',"
       "unsharp=5:5:0.55:5:5:0.0")
fc=[];vs=[];as_=[]
for i,(s,e) in enumerate(SEG):
    d=e-s
    fc.append(f"[0:v]trim={s}:{e},setpts=PTS-STARTPTS[v{i}]")
    fc.append(f"[0:a]atrim={s}:{e},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={d-0.03:.3f}:d=0.03[a{i}]")
    vs.append(f"[v{i}]");as_.append(f"[a{i}]")
fc.append("".join(vs)+f"concat=n={len(SEG)}:v=1:a=0,crop=1080:1920:0:1,{GRADE},format=yuv420p[vo]")
fc.append("".join(as_)+f"concat=n={len(SEG)}:v=0:a=1,aresample=48000[ao]")
subprocess.run(['ffmpeg','-v','error','-y','-i','src.mp4','-filter_complex',';'.join(f for f in fc if '[0:a]' not in f and 'v=0:a=1' not in f),'-map','[vo]','-c:v','libx264','-crf','14','-preset','medium','-r','30','cut.mp4'],check=True)
subprocess.run(['ffmpeg','-v','error','-y','-i','src.mp4','-filter_complex',';'.join(f for f in fc if '[0:a]' in f or 'v=0:a=1' in f),'-map','[ao]','-c:a','pcm_s24le','voice_raw.wav'],check=True)
# edl
out=0;edl=[]
for s,e in SEG: edl.append({'src_start':s,'src_end':e,'out_start':round(out,4)}); out+=e-s
json.dump(edl,open('edl.json','w'),indent=1); print('out dur',out)
