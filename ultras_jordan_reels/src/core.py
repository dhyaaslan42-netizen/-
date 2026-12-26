import cv2,numpy as np,json,os,math,functools,random
from PIL import Image,ImageDraw,ImageFont,ImageFilter
cv2.setNumThreads(1)
S="/tmp/claude-0/s/555668909978/scratchpad/"; W,H,FPS=1080,1920,30
FD=S+"font/خط عام الإبل - 7 أوزان/TheYearofTheCamel-%s.otf"
MM={n:np.memmap(S+f"mm_{n}.raw",np.uint8,"r").reshape(-1,1280,720,3) for n in "abc"}
@functools.lru_cache(64)
def font(w,s): return ImageFont.truetype(FD%w if "/" not in w else w,s,layout_engine=ImageFont.Layout.RAQM)
@functools.lru_cache(400)
def asset(n):
  p=S+(f"as/{n}.png" if not n.startswith("bl/") else n+".png"); a=cv2.imread(p,-1)
  if a is None and os.environ.get('DRAFT'):
    import glob; g=sorted(glob.glob(S+n.split('_')[0]+'_*.png')+glob.glob(S+'bl/old/'+n[3:].split('_')[0]+'_*.png')); a=cv2.imread(g[-1],-1)
  if a is None: raise FileNotFoundError(p)
  return a
def ease(x): x=min(1,max(0,x)); return 1-(1-x)**3
def io(x): x=min(1,max(0,x)); return x*x*(3-2*x)
def cl(x,a=0,b=1): return max(a,min(b,x))
@functools.lru_cache(600)
def text(s,w,size,col=(255,255,255),sh=10,sa=.85,stroke=0,sc=(0,0,0),outline=False,rtl=True):
  """RGBA (BGR order) text with soft shadow"""
  f=font(w,size); kw=dict(direction="rtl",language="ar") if rtl else {}
  b=f.getbbox(s,stroke_width=stroke,**kw); pad=sh*3+6
  w_,h_=b[2]-b[0]+2*pad,b[3]-b[1]+2*pad
  m=Image.new("L",(w_,h_),0); d=ImageDraw.Draw(m); o=(pad-b[0],pad-b[1])
  d.text(o,s,255,font=f,stroke_width=stroke,**kw); full=np.asarray(m,np.float32)/255
  m2=Image.new("L",(w_,h_),0);ImageDraw.Draw(m2).text(o,s,255,font=f,**kw);core=np.asarray(m2,np.float32)/255
  if outline: core=np.clip(full-core,0,1); full=core
  shd=cv2.GaussianBlur(full,(0,0),max(.6,sh)); shd=np.clip(shd*1.7,0,1)*sa; s2=np.roll(full,(max(1,sh//3),),0)*sa*.8 if sh else full*0
  shd=np.maximum(shd,s2) if sh else full*0
  a=full+shd*(1-full)
  rgb=np.zeros((h_,w_,3),np.float32); cc=np.array(col[::-1],np.float32); k=np.array(sc[::-1],np.float32)
  rgb=(core[...,None]*cc+(full-core).clip(0)[...,None]*k)/np.maximum(a,1e-4)[...,None]
  r=np.dstack([rgb.clip(0,255),a]); r.flags.writeable=False
  return r
def pad_of(sh=10): return sh*3+6
def blit(F,im,cx,cy,sc=1,rot=0,al=1,add=False):
  """F float32/uint8 image modified in place. im RGBA float (a 0..1) centred at cx,cy"""
  if al<=.003: return F
  h,w=im.shape[:2]
  M=cv2.getRotationMatrix2D((w/2,h/2),rot,sc); 
  c,s=abs(M[0,0]),abs(M[0,1]); nw,nh=int(h*s+w*c)+2,int(h*c+w*s)+2
  x0,y0=cx-nw/2,cy-nh/2; ix,iy=math.floor(x0),math.floor(y0)
  M[0,2]+=nw/2-w/2+(x0-ix); M[1,2]+=nh/2-h/2+(y0-iy)
  X0,Y0,X1,Y1=max(ix,0),max(iy,0),min(ix+nw+1,F.shape[1]),min(iy+nh+1,F.shape[0])
  if X1<=X0 or Y1<=Y0: return F
  M[0,2]-=X0-ix; M[1,2]-=Y0-iy
  fl=cv2.INTER_AREA if sc<.5 else cv2.INTER_LINEAR
  pm=im.astype(np.float32) if im.dtype!=np.float32 else im
  p=np.dstack([pm[...,:3]*pm[...,3:],pm[...,3]]) if not add=="pm" else pm
  g=cv2.warpAffine(p,M,(X1-X0,Y1-Y0),flags=fl,borderValue=0)*al
  R=F[Y0:Y1,X0:X1].astype(np.float32)
  F[Y0:Y1,X0:X1]=(R*(1-g[...,3:])+g[...,:3]).clip(0,255) if add is not True else (R+g[...,:3]).clip(0,255)
  return F
def rgba(im):
  if im.shape[2]==4: r=im.astype(np.float32); r[...,3]/=255; return r
  return np.dstack([im.astype(np.float32),np.ones(im.shape[:2],np.float32)])
def view(im,w,h,z=1,fx=.5,fy=.5,rot=0):
  """cover-crop im into w×h; z zoom, fx/fy focus 0..1"""
  ih,iw=im.shape[:2]; s=max(w/iw,h/ih)*z
  vw,vh=w/s,h/s; cx=vw/2+(iw-vw)*fx; cy=vh/2+(ih-vh)*fy
  M=cv2.getRotationMatrix2D((cx,cy),rot,s); M[0,2]+=w/2-cx; M[1,2]+=h/2-cy
  return cv2.warpAffine(im[...,:3],M,(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
def sharp(a,k=.45,s=1.6):
  return cv2.addWeighted(a,1+k,cv2.GaussianBlur(a,(0,0),s),-k,0)
def clip(n,t,z=1,fx=.5,fy=.5,rot=0):
  m=MM[n]; i=int(t*30)%len(m); return sharp(view(np.asarray(m[i]),W,H,z,fx,fy,rot),.35)
@functools.lru_cache(8)
def _vig(k,p):
  y,x=np.mgrid[-1:1:H*1j,-1:1:W*1j]; return (1-k*np.clip((x*x*.7+y*y*.8),0,2)**p).clip(0,1).astype(np.float32)[...,None]
def vig(F,k=.5,p=1.2): return (F*_vig(k,p)).astype(np.uint8)
def mono(F,dark=(38,18,6),light=(255,238,214),mix=.0,con=1.15,bri=0):
  g=cv2.cvtColor(F,cv2.COLOR_BGR2GRAY).astype(np.float32)/255; g=np.clip((g-.5)*con+.5+bri,0,1)[...,None]
  o=np.array(dark,np.float32)*(1-g)+np.array(light,np.float32)*g
  return (o*(1-mix)+F*mix).clip(0,255).astype(np.uint8)
_G=None
def grain(F,n,k=9):
  global _G
  if _G is None: _G=np.random.default_rng(1).normal(0,1,(H//2+200,W//2+200)).astype(np.float32); _G=cv2.GaussianBlur(_G,(0,0),.7)*1.4
  r=random.Random(n);y,x=r.randrange(200),r.randrange(200)
  g=cv2.resize(_G[y:y+H//2,x:x+W//2],(W,H))
  return (F.astype(np.float32)+g[...,None]*k).clip(0,255).astype(np.uint8)
class Cut:
  def __init__(s,v,pre,tail):
    d=json.load(open(S+f"cut{v}.json")); s.t=[x+pre for x in d["t"]]; s.txt=d["txt"]; s.pre=pre; s.dur=pre+d["dur"]+tail; s.voice_end=pre+d["dur"]
    s.map=[];s.cut=[]
    for k,(a,b) in enumerate(d["segs"]):
      for i in range(a,b): s.map.append(i); s.cut.append((k,i-a,d["segs"][k-1][1] if k else None))
    s.n=round(s.dur*30); s.t.append(s.voice_end)
  def head(s,n):
    k=n-round(s.pre*30); k=int(cl(k,0,len(s.map)-1)) if k<len(s.map) else min(len(MM["c"])-1,s.map[-1]+k-len(s.map)+1)
    C=MM["c"]
    if k>=len(s.map): return sharp(cv2.resize(np.asarray(C[k]),(W,H),interpolation=cv2.INTER_LANCZOS4),.4)
    f=np.asarray(C[s.map[k]]); seg,i,pe=s.cut[k]; N=5
    if pe and i<N and s.map[k]-i-pe>0:   # optical-flow morph hides the jump
      A=np.asarray(C[min(pe+min(i,1),len(C)-1)]); w=io((i+1)/(N+1))
      ga,gb=[cv2.GaussianBlur(cv2.cvtColor(cv2.resize(x,(180,320),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY),(0,0),1) for x in(A,f)]
      D=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); D.setFinestScale(0)
      up=lambda q:cv2.resize(cv2.GaussianBlur(q,(0,0),2.5),(720,1280),interpolation=cv2.INTER_CUBIC)*4
      ab,ba=up(D.calc(ga,gb,None)),up(D.calc(gb,ga,None))
      y,x=np.mgrid[:1280,:720].astype(np.float32)
      A2=cv2.remap(A,x+ba[...,0]*w,y+ba[...,1]*w,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
      B2=cv2.remap(f,x+ab[...,0]*(1-w),y+ab[...,1]*(1-w),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
      q=cl((w-.42)/.16); f=cv2.addWeighted(A2,1-q,B2,q,0)   # tight hand-over: no double exposure
    return sharp(cv2.resize(f,(W,H),interpolation=cv2.INTER_LANCZOS4),.4)
CH=[(0,2),(3,5),(6,8),(9,11),(12,13),(14,16),(17,19),(20,21),(22,24),(25,27),(28,30),(31,33),(34,35),(36,37),(38,39),(40,42),(43,45),(46,46),(47,48),(49,51),(52,54),(55,57),(58,61),(62,65),(66,67),(68,69),(70,71),(72,73),(74,76),(77,78),(79,79),(80,80),(81,82),(83,86),(87,88),(89,91)]
KEY={3,4,6,8,13,15,16,18,19,23,24,26,29,30,33,36,37,39,41,42,44,45,48,50,51,52,54,55,56,57,60,61,68,69,71,73,76,78,79,80,81,82,87,88,91}
def layout(txt,rng,w,size,maxw,gap):
  f=font(w,size); L=[];line=[];x=0
  for i in range(rng[0],rng[1]+1):
    s="UF13" if i==52 else txt[i]
    if i==53: continue
    ww=f.getlength(s,direction="rtl",language="ar")
    if line and x+gap+ww>maxw: L.append((line,x)); line=[];x=0
    line.append((i,s,ww)); x+=ww+(gap if len(line)>1 else 0)
  L.append((line,x)); return L
def caps(F,C,t,style):
  for a,b in CH:
    t0=C.t[a]; t1=C.t[b+1]
    if a<=52<=b or True: pass
    if t0-.02<=t<t1-.001: break
  else: return F
  w,size,gap,lh,y=style["w"],style["size"],style["gap"],style["lh"],style["y"]
  L=layout(C.txt,(a,b),w,size,style.get("maxw",820),gap); y0=y-(len(L)-1)*lh/2
  for r,(ln,tw) in enumerate(L):
    x=W/2+tw/2
    for i,s,ww in ln:
      cx=x-ww/2; x-=ww+gap; dt=t-C.t[i]; nx=C.t[i+2] if i==52 else C.t[i+1]
      style["f"](F,s,i,dt,t<nx,cx,y0+r*lh,w,size,i in KEY)
  return F
def yalign(s,w,size,cy):
  """centre y so that all words share a baseline"""
  f=font(w,size); b=f.getbbox(s,direction="rtl",language="ar"); r=f.getbbox("ال",direction="rtl",language="ar")
  return cy+((b[1]+b[3])-(r[1]+r[3]))/2
CR={"7sWCdsTv-DM":"AlWehdat Viragiste","oSt3cFxfyK8":"mehsere","rZDW265omGo":"UltrasGreens","AlHd-LoLY04":"AlWehdat Viragiste","Fj0OMFvuFnE":"Ultras Green Knights","NKirr1rG7gA":"Ultras Green Knights","Vwcts0Ef9Ek":"UF13Media","H9WD8OG6oI8":"Ahmad Maani / UF13","tdv_ETdtH0I":"UF13Media","MiUJc-gCzxA":"ULTRAS AL FAISALY","ZqtCbT5dbXI":"UF13Media","AFmDedOXanY":"UF13Media","BvOqbhgTa9k":"خالد سرحان","bOQ73BwcxWQ":"Mohammed Ali","KbMilww7Rjk":"Jabbar Sport","i9jv6vxlaSs":"Nabil Sarsour","I1PvA6RsHaA":"AlWehdat Viragiste","GpjQUvMqI9I":"UF13Media","0mbUpHS4gk4":"Jabbar Sport","2LBeffr7nMw":"ULTRAS AL FAISALY","HNsODud1vBQ":"UF13Media","b65_HhnpxeA":"UF13Media","dqq6LzAs9qw":"Jabbar Sport","oM2P6Dr0Esw":"UF13Media","-bXexQBXFJg":"Jabbar Sport","UME1R7rg8T0":"BEEZ5353","VigGs8zwyq0":"Ultras Green Knights","kCkKACxV6hg":"Abed Al Rahman Al Sayyed","WDyU5wQBsQQ":"UF13Media","HJL0qPOee6g":"AlWehdat Viragiste"}
def credit(F,n,y=1640,al=.75):
  k=n.split(".")[0]
  if k in CR: 
    im=text("YouTube / "+CR[k],"Medium",24,(235,235,235),4,.9,rtl=False); blit(F,im,60+im.shape[1]/2-18,y,al=al)
  return F
