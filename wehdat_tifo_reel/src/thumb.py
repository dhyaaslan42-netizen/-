import numpy as np,cv2,glob
from PIL import Image,ImageDraw,ImageFont
B=np.load('b.npy',mmap_mode='r'); W,H=1080,1920
g=lambda i:cv2.cvtColor(np.ascontiguousarray(B[i]),cv2.COLOR_RGB2GRAY)
c=range(158,215); sh=[cv2.Laplacian(g(i)[430:900],cv2.CV_64F).var() for i in c]; k=c[int(np.argmax(sh))]; print('frame',k,max(sh))
ref=g(k); acc=B[k].astype('f4').copy(); n=1
for i in range(k-3,k+4):
    if i==k: continue
    M=np.eye(2,3,dtype='f4')
    try: cc,M=cv2.findTransformECC(ref,g(i),M,cv2.MOTION_AFFINE,(3,60,1e-5),None,5)
    except cv2.error: continue
    if cc>.93:
        w=cv2.warpAffine(np.ascontiguousarray(B[i]),M,(720,1280),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE).astype('f4')
        d=np.abs(w-B[k]).mean(2,keepdims=True); a=np.exp(-(d/22)**2)*.7; acc+=w*a; n=n+a
print('stack',np.mean(n)); im=(acc/n).clip(0,255)
# stand line lands at y~1010; flare a touch right of centre
z=1.72; fx,fy=[int(v) for v in np.unravel_index(cv2.GaussianBlur(im[430:900,:,0]-im[430:900,:,1]*.8,(0,0),12).argmax(),(470,720))[::-1]]; fy+=430; print('flare',fx,fy)
x0=np.clip(fx-540/z,0,720-1080/z); y0=fy-1330/z
M=np.array([[z,0,-x0*z],[0,z,-y0*z]]); f=cv2.warpAffine(im,M,(W,H),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE).clip(0,255)/255
f=np.clip(f+.55*(f-cv2.GaussianBlur(f,(0,0),2.2)),0,1).astype('f4')
yy,xx=np.mgrid[0:H,0:W].astype('f4'); fX=(fx-x0)*z; fY=1330.
l=f@np.array([.3,.59,.11],'f4')
sm=np.clip((l-.17)/.33,0,1)            # smoke luminance over dark sky
# stand mask: textured region (crowd), filled downwards
v=cv2.GaussianBlur(np.abs(cv2.Laplacian(l,cv2.CV_32F,ksize=3)),(0,0),7); edge=np.zeros(W)
for x in range(W):
    q=np.where(v[:,x]>.16)[0]; q=q[q>700]; edge[x]=q[0] if len(q) else 1000
xs=np.arange(W); r=(xs>560); p=np.polyfit(xs[r],edge[r],1)
for _ in range(6):
    d=np.abs(edge-np.polyval(p,xs)); p=np.polyfit(xs[r&(d<14)],edge[r&(d<14)],1)
edge=np.polyval(p,xs)+8; print('edge',p,edge[::180])
stand=np.clip((yy-edge[None]-4)/10,0,1)
# grade: deep green shadows, flare warm, pitch crushed
gr=np.stack([l*.62,l*1.0,l*.78],-1); f=f*.72+gr*.28; f=np.clip((f-.02)*1.12,0,1)
glow=np.exp(-(((xx-fX)/430)**2+((yy-fY)/400)**2))
f*= (.50+.95*glow)[...,None]*np.where(yy>1500,np.clip(1-(yy-1500)/260,0.05,1),1)[...,None]
sky=np.stack([.012+0*yy,.075+.10*np.clip(yy/1000,0,1),.05+.05*np.clip(yy/1000,0,1)],-1); s=(1-stand)[...,None]; f=f*(1-s*.55)+sky*s*.55
f+=glow[...,None]*np.array([.16,.02,.03],'f4')
FB=glob.glob('../font/*/*-ExtraBold.otf')[0]
def mask(tx,size,cx,by,d=None):
    F=ImageFont.truetype(FB,size); m=Image.new('L',(W,H)); dr=ImageDraw.Draw(m); kw=dict(direction=d) if d else {}
    b=dr.textbbox((0,0),tx,font=F,**kw); dr.text((cx-(b[0]+b[2])/2,by-b[3]),tx,font=F,fill=255,**kw); print(tx,b[2]-b[0],b[3]-b[1]); return np.asarray(m).astype('f4')/255
def put(f,m,col,shadow=.8,occ=None):
    s=np.maximum(cv2.GaussianBlur(np.roll(m,14,0),(0,0),22)*1.2,cv2.GaussianBlur(np.roll(m,7,0),(0,0),5)*.8).clip(0,1)*shadow
    if occ is not None: m=m*occ; s=s*occ
    return f*(1-s[...,None])*(1-m[...,None])+col*m[...,None]
m9=mask("90",890,540,1012)
col=np.stack([.98-.30*np.clip((yy-700)/330,0,1),1.0-.06*np.clip((yy-700)/330,0,1),.96-.32*np.clip((yy-700)/330,0,1)],-1)*(1-.0*yy[...,None])
occ=(1-stand)*(1-.62*cv2.GaussianBlur(sm,(0,0),2)*np.clip((yy-560)/260,0,1))
f=put(f,m9,col,.75,occ)
f*=(1-.5*np.exp(-(((xx-540)/520)**4+((yy-1500)/170)**4)))[...,None]
G=np.array([.17,.92,.46],'f4')
f=put(f,mask("تيفو ظلّ مرفوع",156,540,398,'rtl'),np.array([1,1,1],'f4'),.9)
f=put(f,mask("دقيقة",318,540,1650,'rtl'),G,.95)
f*= (1-.35*np.clip(((xx-540)/760)**2+((yy-960)/1250)**2-.35,0,1))[...,None]
f+=cv2.GaussianBlur(np.random.default_rng(2).normal(0,1,(H,W)).astype('f4'),(0,0),.8)[...,None]*.014
o=(f.clip(0,1)*255).astype('u1')[...,::-1]; cv2.imwrite('thumb.png',o); cv2.imwrite('thumb.jpg',o,[1,95])
r=cv2.rectangle(o.copy(),(0,240),(1079,1680),(0,255,255),2); cv2.imwrite('tprev.jpg',np.hstack([cv2.resize(o,(720,1280),interpolation=3),cv2.copyMakeBorder(cv2.resize(o[240:1680],(240,320),interpolation=3),0,960,20,20,0)]))
