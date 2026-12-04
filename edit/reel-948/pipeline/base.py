import sys,subprocess,cv2,numpy as np
sys.path.insert(0,'/tmp/claude-0/s/567087957445/scratchpad'); from recolor import recolor
src=sys.argv[1]; out=sys.argv[2]; T=41.45
cap=cv2.VideoCapture(src); det=cv2.FaceDetectorYN.create('/tmp/claude-0/s/567087957445/scratchpad/yunet.onnx','',(540,961),0.6); import json; flog=[]
vf=("crop=1080:1920:0:1,eq=contrast=1.08:saturation=1.04:gamma=0.98,vibrance=0.10,"
    "curves=master='0/0.02 0.25/0.22 0.5/0.5 0.78/0.81 1/0.98':r='0/0 0.5/0.51 1/1':b='0/0.03 0.5/0.49 1/0.97',"
    "unsharp=5:5:0.55:5:5:0.0,vignette=angle=PI/5.5:mode=forward,format=yuv420p")
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1922','-r','30','-i','-',
  '-vf',vf,'-c:v','libx264','-preset','slow','-crf','14','-r','30',out],stdin=subprocess.PIPE)
faces=[]; n=0
while True:
  ok,f=cap.read()
  if not ok or n>=int(T*30): break
  if n%6==0:
    d=det.detect(cv2.resize(f,(540,961)))[1]
    if d is not None and len(d):
      b=max(d[:,:4].tolist(),key=lambda r:r[2]*r[3])
      if b[2]>100: faces=[tuple(int(v*2) for v in b)]
    flog.append([n/30]+list(faces[0]) if faces else [n/30])
  r,_=recolor(f,faces); p.stdin.write(r.tobytes()); n+=1
p.stdin.close(); p.wait(); json.dump(flog,open('faces.json','w')); print('frames',n,'face',faces)
