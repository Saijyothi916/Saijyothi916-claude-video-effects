import sys,subprocess,numpy as np,cv2
from rembg import new_session, remove
from PIL import Image
sys.path.insert(0,'/home/user/Saijyothi916-claude-video-effects/scripts')
import fx
W,H=1080,1920
def make():
    tr=fx.Tracker(W,H); s=new_session('u2net_human_seg'); k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(71,71))
    st={'prev':None}
    def run(rgb,ms):
        mp,_=tr(rgb,ms); mp=mp.astype(np.float32)/255           # tight body matte, no background objects
        u2=np.array(remove(Image.fromarray(rgb),session=s,only_mask=True,post_process_mask=False)).astype(np.float32)/255
        band=cv2.dilate((mp>0.3).astype(np.uint8),k).astype(np.float32)   # ~35 px around the body
        band=cv2.GaussianBlur(band,(0,0),6)
        lum=(0.299*rgb[...,0]+0.587*rgb[...,1]+0.114*rgb[...,2])/255
        sat=(rgb.max(2).astype(np.float32)-rgb.min(2))/255
        hairlike=np.clip((0.34-lum)/0.10,0,1)*np.clip((0.35-sat)/0.15,0,1)    # dark, unsaturated = hair
        g=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY).astype(np.float32)/255
        ext=fx.guided(g,u2*band*hairlike,r=4,eps=1e-3)
        m=np.maximum(mp,ext)
        if st['prev'] is not None: m=0.75*m+0.25*st['prev']
        st['prev']=m
        return np.clip(m,0,1)
    return run
if __name__=='__main__':
    src,out=sys.argv[1:3]
    grade="eq=contrast=1.05:brightness=0.015:saturation=1.03"
    dec=subprocess.Popen(['ffmpeg','-v','error','-i',src,'-vf',grade,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    enc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libvpx-vp9','-pix_fmt','yuva420p','-b:v','10M','-deadline','realtime','-cpu-used','8','-row-mt','1','-auto-alt-ref','0',out],stdin=subprocess.PIPE)
    run=make();i=0
    while True:
        b=dec.stdout.read(W*H*3)
        if len(b)<W*H*3:break
        rgb=np.frombuffer(b,np.uint8).reshape(H,W,3)
        m=run(rgb,int(i*1000/30))
        enc.stdin.write(np.dstack([rgb,(m*255).astype(np.uint8)]).tobytes());i+=1
        if i%150==0:print(i,flush=True)
    enc.stdin.close();enc.wait();print('frames',i)
