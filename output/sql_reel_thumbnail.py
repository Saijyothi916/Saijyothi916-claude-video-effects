from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import numpy as np
S='/tmp/claude-0/s/047167438722/scratchpad'; RF='/home/user/Saijyothi916-claude-video-effects/fonts'
def F(p,s,w=None):
    f=ImageFont.truetype(p,s)
    if w: f.set_variation_by_name(w)
    return f
W,H=1080,1920
im=Image.open(f'{S}/thumb/base.png').convert('RGB')
im=ImageEnhance.Contrast(im).enhance(1.05)
im=im.convert('RGBA')
# bottom dark gradient
g=np.zeros((H,W,4),np.uint8); y=np.arange(H)
a=np.clip((y-860)/520,0,1)**1.3*235; g[...,3]=a[:,None].astype(np.uint8); g[...,:3]=(10,12,22)
# subtle top vignette
a2=np.clip((260-y)/260,0,1)*120; g[...,3]=np.maximum(g[...,3],a2[:,None].astype(np.uint8))
im=Image.alpha_composite(im,Image.fromarray(g,'RGBA'))
d=ImageDraw.Draw(im)
AMB=(255,196,64)
def glowtext(xy,txt,f,fill,glow,anchor='mm',stroke=0,r=18):
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ImageDraw.Draw(lay).text(xy,txt,font=f,fill=glow,anchor=anchor,stroke_width=stroke+6,stroke_fill=glow)
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(r)))
    ImageDraw.Draw(im).text(xy,txt,font=f,fill=fill,anchor=anchor,stroke_width=stroke,stroke_fill=(10,10,16))
# pill
fp=F(f'{RF}/Inter.ttf',34,'ExtraBold'); t='SQL INTERVIEW QUESTION'
tw=d.textlength(t,font=fp); x0=(W-tw)/2-34
d.rounded_rectangle([x0,1005,x0+tw+68,1065],30,fill=AMB); d.text((W/2,1036),t,font=fp,fill=(30,20,0),anchor='mm')
# title
fa=F(f'{RF}/Anton-Regular.ttf',250); fb=F(f'{RF}/Anton-Regular.ttf',112)
glowtext((W/2,1205),'TOP 5',fa,AMB,(255,170,40,170),r=26)
glowtext((W/2,1355),'HIGHEST SALARY',fb,(255,255,255),(255,240,215,120),r=16)
# code card
cx0,cy0,cx1,cy1=150,1420,930,1570
sh=Image.new('RGBA',(W,H),(0,0,0,0)); ImageDraw.Draw(sh).rounded_rectangle([cx0,cy0+10,cx1,cy1+10],22,fill=(0,0,0,160)); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
d=ImageDraw.Draw(im)
d.rounded_rectangle([cx0,cy0,cx1,cy1],22,fill=(250,250,251),outline=(255,214,140),width=3)
for i,c in enumerate([(255,95,87),(254,188,46),(40,200,64)]): d.ellipse([cx0+20+i*26,cy0+16,cx0+36+i*26,cy0+32],fill=c)
fm=F(f'{S}/fonts/JetBrainsMono.ttf',44,'Bold'); fmr=F(f'{S}/fonts/JetBrainsMono.ttf',44,'Regular')
def code(x,y,parts):
    for t,k in parts:
        f=fm if k=='kw' else fmr; col={'kw':(12,92,214),'id':(30,30,34),'num':(190,84,10)}[k]
        d.text((x,y),t,font=f,fill=col); x+=d.textlength(t,font=f)
code(cx0+40,cy0+44,[('ORDER BY','kw'),(' Salary','id'),(' DESC','kw')])
code(cx0+40,cy0+96,[('LIMIT','kw'),(' 5','num'),(';','id')])
# telugu hook at top-ish safe zone? keep under card
ft=F(f'{S}/fonts/NotoSansTelugu.ttf',52,'Black')
glowtext((W/2,1618),'ఈ question చాలా important!',ft,(255,246,228),(255,225,170,150),stroke=4,r=14)
im.convert('RGB').save(f'{S}/thumb/cover.jpg',quality=95)
im.convert('RGB').crop((0,240,1080,1680)).resize((540,720)).save(f'{S}/thumb/grid_preview.jpg',quality=90)
