import sys,subprocess,numpy as np,cv2
from rembg import new_session, remove
from PIL import Image
sys.path.insert(0,'/home/user/Saijyothi916-claude-video-effects/scripts')
from fx import guided
src,out=sys.argv[1:3]
W,H=1080,1920
# colour grade only: exposure/contrast/white balance; no smoothing or beauty filters on the face
grade="eq=contrast=1.05:brightness=0.015:saturation=1.03"
dec=subprocess.Popen(['ffmpeg','-v','error','-i',src,'-vf',grade,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
enc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libvpx-vp9','-pix_fmt','yuva420p','-b:v','10M','-deadline','realtime','-cpu-used','8','-row-mt','1','-auto-alt-ref','0',out],stdin=subprocess.PIPE)
s=new_session('u2net_human_seg');prev=None;i=0
while True:
  b=dec.stdout.read(W*H*3)
  if len(b)<W*H*3:break
  rgb=np.frombuffer(b,np.uint8).reshape(H,W,3)
  m=np.array(remove(Image.fromarray(rgb),session=s,only_mask=True,post_process_mask=False)).astype(np.float32)/255
  g=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY).astype(np.float32)/255
  m=guided(g,m,r=6,eps=1e-3)
  if prev is not None: m=0.7*m+0.3*prev
  prev=m
  enc.stdin.write(np.dstack([rgb,(np.clip(m,0,1)*255).astype(np.uint8)]).tobytes());i+=1
  if i%150==0:print(i,flush=True)
enc.stdin.close();enc.wait();print('frames',i)
