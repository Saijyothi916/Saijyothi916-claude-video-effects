import numpy as np, cv2
def recolor(bgr, face_boxes=(), mode='black'):
    hsv=cv2.cvtColor(bgr,cv2.COLOR_BGR2HSV_FULL).astype(np.float32)  # H 0-255
    H=hsv[...,0]*360/256; S=hsv[...,1]/255; V=hsv[...,2]/255
    # hue membership: full 300-334, soft edges to 288 / 342
    m=np.clip((H-288)/12,0,1)*np.clip((342-H)/8,0,1)
    m*=np.clip((S-0.22)/0.15,0,1)*np.clip((V-0.07)/0.08,0,1)
    for (x,y,w,h) in face_boxes:   # protect face (lips, bindi, skin)
        x0,y0=max(0,int(x-0.15*w)),max(0,int(y-0.25*h)); m[y0:int(y+1.15*h), x0:int(x+1.15*w)]=0
    m=cv2.GaussianBlur(m,(0,0),2.0)
    Ht=343.0; Hn=Ht*256/360
    hsv2=hsv.copy()
    if mode=='black':
        # jet black: keep fabric texture as luminance detail, near-neutral (slightly cool) hue
        hsv2[...,0]=220*256/360; hsv2[...,1]=18
        hsv2[...,2]=255*(0.03+0.30*np.power(V,1.6))
    else:
        hsv2[...,0]=Hn
        hsv2[...,1]=np.clip(hsv[...,1]*0.88,0,255)
        hsv2[...,2]=255*np.power(V,1.12)*0.66
    out=cv2.cvtColor(np.clip(hsv2,0,255).astype(np.uint8),cv2.COLOR_HSV2BGR_FULL).astype(np.float32)
    m3=m[...,None]
    return (bgr*(1-m3)+out*m3).astype(np.uint8), m
