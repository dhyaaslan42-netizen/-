import numpy as np, cv2, subprocess, sys, os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
S=sys.argv[1]; MODE=sys.argv[2]  # 'preview' or 'render'
SRC="/root/.claude/uploads/6f1abce4-523f-5084-8cad-129b79b578d7/04461c05-1796396759361765.mov"
W,H,FPS=1512,2688,30; DUR=54.2667; NF=1628
exec(open(S+"/phrases.py",encoding="utf-8").read())   # defines P, LABELS, G, R colors
F800=S+"/fonts/CairoReel-800.ttf"; F900=S+"/fonts/CairoReel-900.ttf"
def ease(x): x=min(max(x,0),1); return x*x*(3-2*x)
def eout(x): x=min(max(x,0),1); return 1-(1-x)**3
# ---------------- text rendering ----------------
_fc={}
def font(path,size):
    k=(path,size)
    if k not in _fc: _fc[k]=ImageFont.truetype(path,size,layout_engine=ImageFont.Layout.RAQM)
    return _fc[k]
def is_rtl(s): return any('؀'<=c<='ۿ' for c in s)
def word_img(txt,size,color,path=F800,maxs=None):
    maxs=maxs or size
    f=font(path,size); d='rtl' if is_rtl(txt) else 'ltr'
    bb=f.getbbox(txt,direction=d,anchor='ls'); pad=int(maxs*0.35)
    w=bb[2]-bb[0]+2*pad; h=int(maxs*2.3)+2*pad; base=pad+int(maxs*1.55)
    m=Image.new("L",(w,h),0); ImageDraw.Draw(m).text((pad-bb[0],base),txt,font=f,fill=255,direction=d,anchor='ls')
    adv=f.getlength(txt,direction=d)
    return m,pad,bb[2]-bb[0],adv
def make_layer(items,space,shadow=0.6,blur=9):
    # items: list of (mask,pad,inkw,color) in visual LEFT->RIGHT order
    tw=sum(i[2] for i in items)+space*(len(items)-1); h=max(i[0].size[1] for i in items)
    padx=60; L=np.zeros((h,tw+2*padx,4),np.float32); x=padx
    masks=[]
    for m,pad,inkw,col in items:
        a=np.asarray(m,np.float32)/255
        x0=x-pad; ww=a.shape[1]; sl=slice(max(0,x0),min(L.shape[1],x0+ww)); asl=slice(sl.start-x0, sl.start-x0+(sl.stop-sl.start))
        masks.append((sl,asl,a,col)); x+=inkw+space
    return masks,(h,tw+2*padx)
class Phrase:
    def __init__(s,words,end,size):
        s.end=end; s.start=words[0][1]-0.03; s.size=size; s.words=[]
        maxs=int(size*max((w[3] if len(w)>3 else 1.0) for w in words))
        for w in words:
            txt,t0=w[0],w[1]; col=w[2] if len(w)>2 and w[2] else (255,255,255); sc=w[3] if len(w)>3 else 1.0
            m,pad,inkw,adv=word_img(txt,int(size*sc),col,F900 if size>=110 else F800,maxs)
            s.words.append(dict(m=np.asarray(m,np.float32)/255,pad=pad,inkw=inkw,col=np.array(col,np.float32),t0=t0))
        space=int(size*0.28)
        vis=list(reversed(s.words))  # RTL: first spoken word on the right
        tw=sum(w['inkw'] for w in vis)+space*(len(vis)-1)
        s.h=max(w['m'].shape[0] for w in vis); s.tw=tw
        x=0
        for w in vis: w['x']=x-w['pad']; x+=w['inkw']+space
        s.big=size>=110
    def render(s,t,cx,cy,frame):
        if t<s.start or t>=s.end: return
        fade=min(1,(s.end-t)/0.08)
        sc=1.0
        if s.big: sc=1.06-0.06*eout((t-s.start)/0.16)
        Wd=s.tw+400; Hd=s.h
        A=np.zeros((Hd,Wd),np.float32); C=np.zeros((Hd,Wd,3),np.float32); off=200
        for w in s.words:
            al=min(1,max(0,(t-w['t0'])/0.09))*fade
            if al<=0: continue
            m=w['m']; x0=w['x']+off; hh,ww=m.shape
            a=m*al; A[:hh,x0:x0+ww]=np.maximum(A[:hh,x0:x0+ww],a)
            C[:hh,x0:x0+ww]+=(w['col'][None,None,:]*a[...,None])
        if A.max()<=0: return
        col=C/np.maximum(A[...,None],1e-6)
        sh=cv2.GaussianBlur(cv2.dilate(A,np.ones((7,7),np.uint8)),(0,0),9)*0.62
        if sc!=1.0:
            A=cv2.resize(A,None,fx=sc,fy=sc,interpolation=cv2.INTER_LINEAR); col=cv2.resize(col,None,fx=sc,fy=sc); sh=cv2.resize(sh,None,fx=sc,fy=sc)
        blit(frame,A,col,sh,cx,cy)
def blit(frame,A,col,sh,cx,cy):
    hh,ww=A.shape; x0=int(cx-ww/2); y0=int(cy-hh/2)
    fx0,fy0=max(0,x0),max(0,y0); fx1,fy1=min(W,x0+ww),min(H,y0+hh)
    if fx1<=fx0 or fy1<=fy0: return
    a=A[fy0-y0:fy1-y0,fx0-x0:fx1-x0,None]; s_=sh[fy0-y0:fy1-y0,fx0-x0:fx1-x0,None]; c=col[fy0-y0:fy1-y0,fx0-x0:fx1-x0]
    reg=frame[fy0:fy1,fx0:fx1]
    reg*= (1-s_)
    reg[:]=reg*(1-a)+c*a
class Label:
    def __init__(s,a,b,txt,y,size,alpha,path=F800):
        s.a,s.b,s.y,s.alpha=a,b,y,alpha
        f=font(path,size); d='rtl' if is_rtl(txt) else 'ltr'
        bb=f.getbbox(txt,direction=d); pad=40
        m=Image.new("L",(bb[2]-bb[0]+2*pad,bb[3]-bb[1]+2*pad),0)
        ImageDraw.Draw(m).text((pad-bb[0],pad-bb[1]),txt,font=f,fill=255,direction=d)
        s.m=np.asarray(m,np.float32)/255
        s.sh=cv2.GaussianBlur(cv2.dilate(s.m,np.ones((5,5),np.uint8)),(0,0),6)*0.6
    def render(s,t,frame):
        if t<s.a or t>=s.b: return
        f=min(1,(t-s.a)/0.2,(s.b-t)/0.2)*s.alpha
        col=np.ones(s.m.shape+(3,),np.float32)*255
        blit(frame,s.m*f,col,s.sh*f,W/2,s.y)
PH=[Phrase(*p) for p in P]
LB=[Label(*l) for l in LABELS]
# ---------------- B-roll ----------------
def load(n): return cv2.cvtColor(cv2.imread(S+"/img/"+n),cv2.COLOR_BGR2RGB).astype(np.float32)
IM={k:load(v) for k,v in dict(tent="tent.jpg",mem="group_memorial.jpg",cover="case_cover.jpg",close="case_close.jpg").items()}
BG={}
def bgof(k):
    if k not in BG:
        im=IM[k]; h,w=im.shape[:2]; s=max(W/w,H/h); r=cv2.resize(im,(int(w*s)+2,int(h*s)+2))
        y=(r.shape[0]-H)//2; x=(r.shape[1]-W)//2; r=r[y:y+H,x:x+W]
        r=cv2.GaussianBlur(r,(0,0),40)*0.32; BG[k]=r
    return BG[k]
def view(im,cx,cy,cw,ow,oh):
    # crop centred (cx,cy) of width cw (source px) with aspect ow/oh -> resize to (ow,oh)
    ch=cw*oh/ow; h,w=im.shape[:2]
    cw=min(cw,w); ch=cw*oh/ow
    if ch>h: ch=h; cw=ch*ow/oh
    cx=min(max(cx,cw/2),w-cw/2); cy=min(max(cy,ch/2),h-ch/2)
    s=ow/cw; M=np.float32([[s,0,-(cx-cw/2)*s],[0,s,-(cy-ch/2)*s]])
    return cv2.warpAffine(im,M,(ow,oh),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
GRAD=np.clip((np.arange(H)-H*0.58)/(H*0.30),0,1)[:,None,None]*0.55
def finish_broll(fr):
    fr*= (1-GRAD); return fr
def kb(p,a,b): return a+(b-a)*ease(p)
def broll(name,tl,dur):
    p=tl/dur
    if name=="tent1" or name=="tent2":
        im=IM["tent"]; fr=bgof("tent").copy(); bh=int(W/1.264); y0=int(1130-bh/2)
        if name=="tent1": v=view(im,kb(p,404,470),kb(p,320,300),kb(p,809,700),W,bh)
        else: v=view(im,kb(p,330,420),kb(p,300,290),kb(p,560,480),W,bh)
        fr[y0:y0+bh]=v
        e=np.ones((bh,1,1),np.float32); f=18; e[:f,0,0]=np.linspace(0,1,f); e[-f:,0,0]=np.linspace(1,0,f)
        fr[y0:y0+bh]=fr[y0:y0+bh]*e+bgof("tent")[y0:y0+bh]*(1-e)
        return finish_broll(fr)
    if name=="mem":
        return finish_broll(view(IM["mem"],kb(p,1570,1575),kb(p,1260,1180),kb(p,1500,1330),W,H))
    if name=="dub":
        cw=kb(p,1150,560)*(1-0.05*eout((tl-(25.38-23.30))/0.25) if tl>25.38-23.30 else 1)
        return finish_broll(view(IM["mem"],1577,kb(p,1150,860),cw,W,H))
    if name=="cover":
        im=IM["cover"]; fr=bgof("cover").copy(); bh=int(W*im.shape[0]/im.shape[1]); bh=min(bh,H); y0=(H-bh)//2-80
        fr[y0:y0+bh]=view(im,kb(p,215,205),kb(p,330,470),kb(p,431,300),W,bh)
        return finish_broll(fr)
    if name=="close":
        im=IM["close"]
        fr=view(im,kb(p,1142,1100),kb(p,1500,1150),kb(p,2284,1500),W,H)
        dk=1-0.5*ease((tl-(29.45-27.62))/0.3)   # darken page as the verdict appears
        gray=fr.mean(axis=2,keepdims=True); fr=(fr*0.75+gray*0.25)*dk
        return finish_broll(fr)
    if name=="aval": return aval(tl)
# ------------- illustrative avalanche (clearly labelled) -------------
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
SKY=np.dstack([12+18*(yy/H),20+26*(yy/H),38+40*(yy/H)])
rng=np.random.default_rng(3); FL=np.c_[rng.uniform(0,W,260),rng.uniform(0,H,260),rng.uniform(2,6,260),rng.uniform(40,120,260)]
def slope_y(x): return 1720-(x)*0.62
SLOPE=(yy>slope_y(xx)).astype(np.float32)[...,None]
SNOW=np.dstack([np.full((H,W),128.),np.full((H,W),142.),np.full((H,W),168.)])*(1.0-0.45*np.clip((yy-1500)/1188,0,1))[...,None]
MOON=np.exp(-((xx-1150)**2+(yy-520)**2)/(2*260**2))[...,None]*np.array([40,45,60])
BASEAV=(SKY+MOON)*(1-SLOPE)+SNOW*SLOPE
def aval(tl):
    img=Image.fromarray(np.clip(BASEAV,0,255).astype(np.uint8)); d=ImageDraw.Draw(img)
    ang=math.atan(0.62); dx,dy=math.cos(ang),-math.sin(ang); nx,ny=-math.sin(ang),-math.cos(ang)
    # shelf cut into slope + tent
    xl,xr=280,780; yf=slope_y(xl)
    d.polygon([(xl,yf),(xr,yf),(xr,slope_y(xr))],fill=(34,44,66))          # snow dug out of the slope
    d.line([(xr,yf),(xr,slope_y(xr))],fill=(170,182,205),width=5)           # cut wall
    tx=520; ty=yf
    d.polygon([(tx-190,ty),(tx+190,ty),(tx+140,ty-170),(tx-140,ty-170)],fill=(62,70,78))
    d.line([(tx-140,ty-170),(tx+140,ty-170)],fill=(30,34,40),width=6)
    t0,t1=45.35-45.05,47.38-45.05
    pr=eout(max(0,(tl-t0))/(t1-t0)) if tl>t0 else 0
    sx=1080-pr*(1080-400); sy=slope_y(sx)
    L_,T_=640,150
    # release crown (scar) where slab started
    d.line([(1080+T_*nx,slope_y(1080)+T_*ny),(1080+L_*dx+T_*nx,slope_y(1080)+L_*dy+T_*ny)],fill=(100,118,150),width=6)
    pts=[(sx,sy),(sx+L_*dx,sy+L_*dy),(sx+L_*dx+T_*nx,sy+L_*dy+T_*ny),(sx+T_*nx,sy+T_*ny)]
    d.polygon(pts,fill=(238,243,251),outline=(110,130,165),width=6)
    if pr>0.02:
        for k in range(6):  # motion lines
            o=40+k*45; d.line([(sx+L_*dx*0.5+o*dx+ (k-2)*12*nx, sy+L_*dy*0.5+o*dy+(k-2)*12*ny),(sx+L_*dx*0.5+o*dx+120*dx+(k-2)*12*nx, sy+L_*dy*0.5+o*dy+120*dy+(k-2)*12*ny)],fill=(220,228,240),width=3)
    fr=np.asarray(img,np.float32).copy()
    for fx,fy,r,sp in FL[:int(60+200*pr)]:
        px=int((fx+tl*sp*0.4)%W); py=int((fy+tl*sp)%H)
        cv2.circle(fr,(px,py),int(r),(235,240,250),-1)
    if tl>t1 and tl<t1+0.35:
        k=(1-(tl-t1)/0.35)*16; fr=np.roll(fr,(int(k*math.sin(tl*90)),int(k*math.cos(tl*70))),(0,1))
    return finish_broll(fr)
# ---------------- A-roll framing ----------------
FACE=(756,960)
ZK=[(0,1.0),(1.9,1.03),(2.05,1.10),(2.55,1.12),(5.25,1.0),(5.55,1.0),(5.68,1.08),(9.6,1.10),
    (13.25,1.0),(13.31,1.0),(13.37,1.16),(15.45,1.08),(17.3,1.0),(18.95,1.03),(19.07,1.07),(21.1,1.09),(21.2,1.03),(23.3,1.07),
    (31.0,1.0),(33.2,1.02),(33.3,1.05),(34.3,1.05),(34.4,1.08),(35.4,1.08),(35.5,1.11),(36.6,1.11),(36.8,1.02),(37.4,1.02),(37.5,1.09),
    (39.2,1.03),(43.25,1.09),(43.35,1.13),(44.45,1.13),(44.55,1.16),(45.05,1.16),
    (48.3,1.0),(51.1,1.09),(51.9,1.10),(52.0,1.14),(52.84,1.15),(52.94,1.22),(54.27,1.24)]
ZT=np.array([k[0] for k in ZK]); ZV=np.array([k[1] for k in ZK])
SHAKES=[13.31,25.38,29.63,47.38,52.88,5.62]
def zoom(t): return float(np.interp(t,ZT,ZV))
LUT=np.clip(np.arange(256)+np.sin((np.arange(256)/255-0.5)*2*np.pi)*-4.5,0,255).astype(np.uint8)  # very mild S-curve
def aroll(fr,t):
    s=zoom(t); dx=dy=0
    for sh in SHAKES:
        if 0<=t-sh<0.3: k=(1-(t-sh)/0.3)*10; dx+=k*math.sin(t*95); dy+=k*math.cos(t*77)
    if s!=1.0 or dx or dy:
        cx,cy=FACE; M=np.float32([[s,0,cx-s*cx+dx],[0,s,cy-s*cy+dy]])
        fr=cv2.warpAffine(fr,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
    return cv2.LUT(fr,LUT)
# ---------------- edit decision list ----------------
EDL=[(2.55,5.25,"tent1"),(9.60,13.31,"mem"),(15.45,17.30,"tent2"),(23.30,26.15,"dub"),(26.15,27.62,"cover"),(27.62,31.00,"close"),(45.05,48.30,"aval")]
HARD={13.31,26.15}   # hard cuts on hits / doc-to-doc handled with short dissolve except these
XF=0.2
def grain(fr,i):
    g=np.random.default_rng(i).normal(0,5,(H//2,W//2,1)).astype(np.float32); g=cv2.resize(g,(W,H))[...,None]
    return fr+g
def compose(i,afr):
    t=i/FPS
    base=aroll(afr,t).astype(np.float32)
    out=base
    for a,b,n in EDL:
        if a-XF/2<=t<b+XF/2:
            w=1.0
            if a not in HARD and t<a+XF/2: w=ease((t-(a-XF/2))/XF)
            elif a in HARD and t<a: w=0
            if b not in HARD and t>b-XF/2: w=min(w,ease(((b+XF/2)-t)/XF))
            elif b in HARD and t>=b: w=0
            if w>0:
                tl=max(0,t-a); br=grain(broll(n,tl,b-a),i)
                out=out*(1-w)+br*w
    # flash on biggest hits (subtle)
    for hit in (13.31,25.38,52.88):
        if 0<=t-hit<0.1: out=out+(1-(t-hit)/0.1)*28
    for p in PH:
        p.render(t,W/2,1930,out)
    for l in LB: l.render(t,out)
    return np.clip(out,0,255).astype(np.uint8)
def frames():
    p=subprocess.Popen(["ffmpeg","-v","error","-i",SRC,"-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
    i=0
    while True:
        b=p.stdout.read(W*H*3)
        if len(b)<W*H*3: break
        yield i,np.frombuffer(b,np.uint8).reshape(H,W,3).copy(); i+=1
if MODE=="preview":
    want=[int(round(float(x)*FPS)) for x in sys.argv[3].split(",")]
    for i,fr in frames():
        if i in want:
            o=compose(i,fr); cv2.imwrite(f"{S}/pv_{i/FPS:05.2f}.jpg",cv2.cvtColor(cv2.resize(o,(504,896),interpolation=cv2.INTER_AREA),cv2.COLOR_RGB2BGR))
        if i>max(want): break
else:
    OUT=sys.argv[3]
    enc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r","30","-i","-",
        "-i",S+"/audio/master.wav","-map","0:v","-map","1:a","-c:v","libx264","-preset","slow","-crf","15","-profile:v","high","-pix_fmt","yuv420p",
        "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-color_range","tv",
        "-c:a","aac","-b:a","320k","-ar","48000","-shortest","-movflags","+faststart",OUT],stdin=subprocess.PIPE)
    n=0
    for i,fr in frames():
        enc.stdin.write(compose(i,fr).tobytes()); n+=1
        if i%150==0: print("frame",i,flush=True)
    enc.stdin.close(); enc.wait(); print("done",n)
