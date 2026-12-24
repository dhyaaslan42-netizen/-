import cv2,numpy as np
from rend import txt,lat,over,drop,GOLD,F
W,H=1080,1920; K=2.95; X0=W/2-335*K; Y0=425
src=cv2.imread("w/tifo.jpg"); im=cv2.resize(src,None,fx=K,fy=K,interpolation=cv2.INTER_LANCZOS4); im=cv2.addWeighted(im,1.4,cv2.GaussianBlur(im,(0,0),2.6),-.4,0)
M=np.float32([[1,0,X0],[0,1,Y0]]); ph=cv2.warpAffine(im,M,(W,H),borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
top=cv2.GaussianBlur(ph[Y0+6:Y0+7],(0,0),40); ph[:Y0+6]=top
yy=np.mgrid[0:H,0:W][0].astype(np.float32)
# sky mask: smooth blue connected to the top of the photo -> text sits behind the real tifo and flags
s=cv2.bilateralFilter(src,7,30,7).astype(np.float32); ref=np.array([cv2.GaussianBlur(s,(0,0),12)[8,:].mean(0)]); hsv=cv2.cvtColor(s.astype(np.uint8),cv2.COLOR_BGR2HSV)
sk=((hsv[...,0]>92)&(hsv[...,0]<108)&(hsv[...,1]>75)&(hsv[...,2]>185)).astype(np.uint8); n,l=cv2.connectedComponents(sk); keep=np.unique(l[2,sk[2]>0]); sk=np.isin(l,keep)&(sk>0); sk[230:]=0
sk=cv2.morphologyEx(sk.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((2,2),np.uint8)).astype(np.float32)
m=cv2.warpAffine(cv2.GaussianBlur(cv2.resize(sk,None,fx=K,fy=K,interpolation=cv2.INTER_CUBIC),(0,0),1.3),M,(W,H)); m[:Y0+8]=1; m=np.clip((m-.35)/.5,0,1)[...,None]
o=ph*(1-.42*np.clip(1-yy/950,0,1)[...,None]*m)      # deepen only the sky
back=o.copy(); a=lat("3D",620)[0]; x=W/2-a.shape[1]/2; y=228
for d in range(26,0,-1): over(back,a,x+d*.8,y+d,(40,95,150))
drop(back,a,x,y,30,38,14,.45); 
for d in range(26,0,-1): over(back,a,x+d*.8,y+d,(38+d*.3,92,148))
over(back,a,x,y,(120,205,250))
o=o*(1-m)+back*m
o*=(1-.95*np.clip((yy-1290)/230,0,1)**1.1)[...,None]; o*=(1-.35*np.clip((130-yy)/130,0,1))[...,None]
def line(s,w,sz,y,col):
    b,asc,pd=txt(s,(w,sz)); x=W/2-b.shape[1]/2; drop(o,b,x,y-asc,8,10,5,.95); over(o,b,x,y-asc,col)
o*=np.clip((1700-yy)/140,0,1)[...,None]
line("أول تيفو","ExtraBold",240,1490,(255,255,255)); line("في الملاعب الأردنية","Bold",108,1650,GOLD)
o=np.clip(o,0,255).astype(np.uint8); O="/home/user/-/tifo_reel/thumbnail.png"; cv2.imwrite(O,o)
g=cv2.resize(o[240:1680],(270,360),interpolation=cv2.INTER_AREA); p=cv2.resize(o,(720,1280),interpolation=cv2.INTER_AREA); c=np.zeros((1280,1010,3),np.uint8); c[:,:720]=p; c[60:420,730:1000]=g; c[480:480+180,790:925]=cv2.resize(g,(135,180),interpolation=cv2.INTER_AREA); cv2.imwrite("w/th.png",c)
