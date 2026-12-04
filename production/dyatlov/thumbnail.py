import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
S="/tmp/claude-0/s/446537099159/scratchpad"
W,H=1080,1920
fr=cv2.cvtColor(cv2.imread(S+"/thumb/g_54.1.jpg"),cv2.COLOR_BGR2RGB).astype(np.float32)
# user frame: scale 0.95 around the face, original pixels only rescaled
s=0.95; cx=690; Y0=360; sy0=430
M=np.float32([[s,0,W/2-cx*s],[0,s,Y0-sy0*s]])
user=cv2.warpAffine(fr,M,(W,H),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE)
# archival tent photo banner (public domain, 26 Feb 1959)
tent=cv2.cvtColor(cv2.imread(S+"/img/tent.jpg"),cv2.COLOR_BGR2RGB).astype(np.float32)
th=int(W/tent.shape[1]*tent.shape[0]); tent=cv2.resize(tent,(W,th),interpolation=cv2.INTER_CUBIC)
gray=tent.mean(2,keepdims=True); tent=gray*np.array([0.92,0.97,1.05])  # cold B&W
top=np.zeros((H,W,3),np.float32); top[:th]=tent[:th]; top[:th]*=0.78
y=np.arange(H)[:,None,None].astype(np.float32)
a=np.clip((Y0+170-y)/240,0,1)   # banner fades into the frame above the cap
img=top*a+user*(1-a)
# vignette + bottom darkening for text legibility
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
vig=1-0.35*(((xx-W/2)/(W*0.75))**2+((yy-H*0.5)/(H*0.7))**2)
img*=np.clip(vig,0.55,1)[...,None]
img*=(1-0.55*np.clip((yy-950)/450,0,1))[...,None]
im=Image.fromarray(np.clip(img,0,255).astype(np.uint8)).convert("RGBA")
F9=S+"/fonts/CairoReel-900.ttf"; F8=S+"/fonts/CairoReel-800.ttf"
def text(layer_img,xy,txt,size,fill,path=F9,shadow=(0,0,0,190),blur=14,anchor="mm"):
    f=ImageFont.truetype(path,size,layout_engine=ImageFont.Layout.RAQM)
    sh=Image.new("RGBA",layer_img.size,(0,0,0,0)); d=ImageDraw.Draw(sh)
    d.text(xy,txt,font=f,fill=shadow,direction="rtl",anchor=anchor,stroke_width=6,stroke_fill=shadow)
    layer_img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    ImageDraw.Draw(layer_img).text(xy,txt,font=f,fill=fill,direction="rtl",anchor=anchor)
GOLD=(230,196,111,255); RED=(226,58,52,255); WH=(255,255,255,255)
# small top kicker
text(im,(W/2,150),"لغز جبال الأورال · 1959",52,GOLD,F8)
# label on the archival photo (honest)
text(im,(W/2,212),"صورة حقيقية من موقع الخيمة",30,(255,255,255,200),F8,blur=8)
# main title (inside the 3:4 grid-safe area)
text(im,(W/2,1150),"وين راح",150,WH)
text(im,(W/2,1345),"لسانها؟",230,RED)
# thin gold rule
d=ImageDraw.Draw(im); d.line([(W/2-120,1500),(W/2+120,1500)],fill=GOLD,width=5)
text(im,(W/2,1560),"9 متسلقين · ولا واحد رجع",44,(255,255,255,235),F8,blur=8)
out=im.convert("RGB")
out.save("/home/user/Dyatlov_Reel_Thumbnail.jpg",quality=96,subsampling=0)
out.save("/home/user/Dyatlov_Reel_Thumbnail.png")
# previews of how Instagram crops it
p=out.resize((360,640)); g34=out.crop((0,240,1080,1680)).resize((270,360)); g11=out.crop((0,420,1080,1500)).resize((270,270))
c=Image.new("RGB",(360+270+40,640),(30,30,30)); c.paste(p,(0,0)); c.paste(g34,(380,0)); c.paste(g11,(380,370)); c.save(S+"/thumb/preview.jpg")
