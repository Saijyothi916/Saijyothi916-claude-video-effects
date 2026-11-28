import cv2, numpy as np, mediapipe as mp, os, sys
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
M='/home/user/Saijyothi916-claude-video-effects/models/selfie_segmenter.tflite'
seg=vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=mpt.BaseOptions(model_asset_path=M),running_mode=vision.RunningMode.VIDEO,output_confidence_masks=True))
os.makedirs('build/cut',exist_ok=True)
cap=cv2.VideoCapture('src/in.mp4'); f=0; prev=None
need=lambda f:(760<=f<=910) or (f>=1000)
while True:
    ok,fr=cap.read()
    if not ok: break
    if need(f):
        rgb=cv2.cvtColor(fr,cv2.COLOR_BGR2RGB)
        r=seg.segment_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb),int(f*1000/30))
        m=r.confidence_masks[0].numpy_view().copy()
        if m.ndim==3: m=m[...,0]
        m=cv2.resize(m,(fr.shape[1],fr.shape[0]))
        if prev is not None: m=0.6*m+0.4*prev
        prev=m
        a=np.clip((m-0.35)/0.3,0,1)
        a=cv2.GaussianBlur(a,(0,0),1.6)
        out=np.dstack([fr,(a*255).astype(np.uint8)])
        out=cv2.resize(out,(540,961),interpolation=cv2.INTER_AREA)
        cv2.imwrite(f'build/cut/{f:05d}.png',out)
    f+=1
print('frames',f)
