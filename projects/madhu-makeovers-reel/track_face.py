import sys, json, subprocess, numpy as np, cv2
W,H=540,960
det=cv2.FaceDetectorYN.create("/home/user/Saijyothi916-claude-video-effects/models/yunet.onnx","",(W,H),0.6)
p=subprocess.Popen(["ffmpeg","-v","error","-i",sys.argv[1],"-vf",f"scale={W}:{H},fps=30","-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE)
out=[];last=None
while True:
    b=p.stdout.read(W*H*3)
    if len(b)<W*H*3: break
    f=np.frombuffer(b,np.uint8).reshape(H,W,3)
    _,faces=det.detect(f)
    if faces is not None and len(faces):
        x,y,w,h=max(faces,key=lambda r:r[2]*r[3])[:4]
        last=[(x+w/2)*2,(y+h/2)*2,max(w,h)*2]
    out.append(last)
# fill gaps, smooth
first=next(o for o in out if o)
out=[o or first for o in out]
a=np.array(out,float)
for i in range(1,len(a)): pass
k=np.ones(9)/9
sm=np.stack([np.convolve(np.pad(a[:,j],4,mode='edge'),k,'valid') for j in range(3)],1)
json.dump(sm.tolist(),open(sys.argv[2],"w"))
print(len(sm),sm[::150].round())
