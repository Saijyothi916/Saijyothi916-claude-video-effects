import sys,subprocess,numpy as np,cv2
sys.path.insert(0,'/home/user/Saijyothi916-claude-video-effects/scripts')
import fx
src,out,faces_out=sys.argv[1:4]
W,H=1080,1920
grade="eq=contrast=1.06:brightness=0.02:saturation=1.06,vibrance=0.10,unsharp=5:5:0.6"
dec=subprocess.Popen(['ffmpeg','-v','error','-i',src,'-vf',grade,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
enc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libvpx-vp9','-pix_fmt','yuva420p','-b:v','8M','-deadline','realtime','-cpu-used','8','-row-mt','1','-auto-alt-ref','0',out],stdin=subprocess.PIPE)
tr=fx.Tracker(W,H);faces=[];i=0
while True:
  b=dec.stdout.read(W*H*3)
  if len(b)<W*H*3:break
  rgb=np.frombuffer(b,np.uint8).reshape(H,W,3)
  m,face=tr(rgb,int(i*1000/30))
  faces.append(face)
  enc.stdin.write(np.dstack([rgb,m]).tobytes());i+=1
  if i%300==0:print(i,flush=True)
enc.stdin.close();enc.wait()
import json;json.dump([[float(x) for x in f] if f else None for f in faces],open(faces_out,'w'))
print('frames',i)
