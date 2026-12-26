from core import *
C=Cut(2,1.1,1.7);T=C.t;SC=[]
GR=(60,235,120);BL=(70,190,255);YE=(255,214,40)
BEAT=60/112
def scene(t0):
  def d(f): SC.append((t0,f)); return f
  return d
def shake(t,t0,k=26): 
  d=t-t0; a=k*math.exp(-d*9) if d>=0 else 0; return a*math.sin(d*70),a*math.cos(d*57)
def pop(F,cx=0,cy=0):
  if abs(cx)+abs(cy)<.5: return F
  return cv2.warpAffine(F,np.float32([[1.03,0,cx-16],[0,1.03,cy-28]]),(W,H),borderMode=cv2.BORDER_REFLECT)
def rgbs(F,k):
  k=int(k)
  if k<1: return F
  o=F.copy(); o[...,2]=np.roll(F[...,2],k,1); o[...,0]=np.roll(F[...,0],-k,1); return o
def whip(F,d,dur=.13,dirx=1):  # directional blur entrance
  if 0<=d<dur: k=int(170*(1-d/dur))|1; F=cv2.blur(F,(k,1) if dirx else (1,k))
  return F
def vivid(F,s=1.18,c=1.08):
  g=F.mean(2,keepdims=True).astype(np.float32); return ((g+(F-g)*s-118)*c+116).clip(0,255).astype(np.uint8)
def fx(F,t,t0,k=1,wd=1):
  F=whip(F,t-t0,.12,wd); F=rgbs(F,16*math.exp(-(t-t0)*14)*k); return pop(F,*shake(t,t0,22*k))
def beat(t): x=(t%BEAT)/BEAT; return .035*math.exp(-x*6)
def vid(n,ts,z=1.05,fx_=.5,fy=.5,wd=1,g=.35,sp=1):
  def f(t,t0,t1): return fx(vig(vivid(clip(n,ts+(t-t0)*sp,z+g*(t-t0)*.35+beat(t),fx_,fy)),.35),t,t0,1,wd)
  return f
def still(name,z=1,fx0=.3,fx1=.7,fy=.5,wd=1,band=False):
  """full-bleed archive crop with fast camera travel"""
  def f(t,t0,t1):
    a=asset(name); u=io((t-t0)/max(.4,t1-t0)); d=t-t0; ih,iw=a.shape[:2]
    if iw<700:  # low-res: keep it large but not full height, over its own blur
      B=cv2.resize(cv2.GaussianBlur(cv2.resize(view(a,W//8,H//8),(W//8,H//8)),(0,0),7),(W,H)); B=(B*.42).astype(np.uint8)
      hh=1180; I=sharp(view(a,W,hh,z+.10*d+beat(t),fx0+(fx1-fx0)*u,fy),.7,2.2); y=230
      m=np.ones((hh,1,1),np.float32); r=np.linspace(0,1,150)[:,None,None]; m[:150]=r; m[-150:]=r[::-1]; B[y:y+hh]=(I*m+B[y:y+hh]*(1-m)).astype(np.uint8); F=B
    else: F=sharp(view(a,W,H,z+.12*d+beat(t),fx0+(fx1-fx0)*u,fy),.6,2.2)
    F=fx(vig(vivid(F,1.12),.42),t,t0,1,wd); F=np.ascontiguousarray(F); return credit(F,name,1650,.8)
  return f
def big(s,n,ts,size,name=None,y=700,cal=(1,1,1)):
  """giant date filled with the live crowd"""
  def f(t,t0,t1):
    d=t-t0; V=vivid(clip(n,ts+d,1.1+.1*d,.4,.6),1.4,1.2); B=(cv2.GaussianBlur(V,(0,0),14)*.16).astype(np.uint8)
    F=np.ascontiguousarray(B); k=ease(d/.18); sc=(2.6-1.6*k)+.07*d+beat(t)
    im=text(s,"ExtraBold",size,(255,255,255),0,0,rtl=False); L=np.zeros((H,W,4),np.float32); L[...,:3]=np.clip(V.astype(np.float32)*1.35+45,0,255)
    m=np.zeros((H,W,3),np.uint8); blit(m,im,540,y,sc); al=m[...,:1].astype(np.float32)/255
    F=(F*(1-al)+L[...,:3]*al).astype(np.uint8)
    o=text(s,"ExtraBold",size,(255,255,255),0,0,stroke=4,outline=True,rtl=False); blit(F,o,540,y,sc,0,.9)
    if name: blit(F,text(name,"ExtraBold",96,(255,255,255),12),540,y-size*.62-70,1,0,ease((d-.08)/.2))
    F=pop(rgbs(F,18*math.exp(-d*10)),*shake(t,t0,30))
    if d<.1: F=cv2.addWeighted(F,1,np.full_like(F,255),.55*(1-d/.1),0)
    return np.ascontiguousarray(F)
  return f
head=lambda t,t0,t1:C.head(round(t*30))
SC.append((0,lambda t,t0,t1:np.zeros((H,W,3),np.uint8)))
q=[("b",5.0,1.9,.55,.45),("a",14.5,2.1,.2,.75),("b",10.,2.4,.45,.47),("a",4,1.9,.4,.6),("b",13,1.5,.75,.5),("a",16,2.6,.1,.85),("b",7,2.0,.9,.48)]
x0=T[0]-.05;st=(T[6]-x0)/len(q)
def neutral(f):  # hook stays colour-neutral so it does not give the answer away
  def g(t,t0,t1):
    F=f(t,t0,t1); F=mono(F,(10,8,12),(225,240,255),.18,1.45,-.06); F=np.ascontiguousarray(F)
    if t-t0<.07: F[:]=(F*.35+165).clip(0,255)
    return F
  return g
for k,a in enumerate(q): SC.append((x0+k*st,neutral(vid(*a,wd=k%2,g=1.2))))
SC.append((T[6],vid("b",4.4,1.0,.5,.5))); SC.append(((T[8]-.08),vid("a",13.6,1.0,.4,.6)))
SC.append((T[9],head)); SC.append((T[12]-.05,vid("a",15,1.05,.3,.6,1,.6))); SC.append((T[14],vid("a",2.2,1.35,.2,.5,0,.6)))
SC.append((T[17],still("BvOqbhgTa9k.hqdefault",1.0,.75,.6,.4)))
@scene(T[19])
def _(t,t0,t1):
  F=np.ascontiguousarray((view(asset("BvOqbhgTa9k.hq3"),W,H,1.1,.4+.2*(t-t0),.5)*.38).astype(np.uint8)); F=cv2.GaussianBlur(F,(0,0),5); d=t-t0
  k=int(cl(1+d*30*1.1,1,40)); L=rgba(asset(f"bl/greens_{k:03d}")); blit(F,L,540,760,1.55*(1.25-.25*ease(d/.25))+beat(t)); credit(F,"bOQ73BwcxWQ",1650); return np.ascontiguousarray(fx(F,t,t0,.7))
SC.append((T[22]-.05,big("2008","a",15.5,430,"إبريل")))
SC.append((T[25],still("BvOqbhgTa9k.hq2",1.0,.45,.6,.5,0)))
SC.append((T[27],still("bOQ73BwcxWQ.hqdefault",1.0,.4,.6,.5)))
SC.append((T[28],head))
SC.append((T[34],still("KbMilww7Rjk.maxresdefault",1.0,.15,.35,.5))); SC.append((T[36],still("KbMilww7Rjk.maxres1",1.0,.05,.4,.5,0)))
SC.append((T[38],big("2016","a",5.2,430,"GREEN MEN")))
SC.append((T[40],still("i9jv6vxlaSs.maxresdefault",1.05,.3,.75,.55)))
SC.append((T[41]+.1,still("I1PvA6RsHaA.maxres2",1.25,.35,.7,.55,0)))
SC.append((T[43],big("2018","a",12.2,430,"GREEN KNIGHTS")))
SC.append((T[46],head)); SC.append((T[47],vid("b",8.2,1.05,.4,.5,1,.7)))
SC.append((T[49],still("GpjQUvMqI9I.maxres3",1.28,.8,.35,.55)))
SC.append((T[52]-.03,still("0mbUpHS4gk4.maxresdefault",1.45,.58,.67,.72,0)))
SC.append((T[55]-.03,big("22.10","b",11,390,None,560)))
@scene(T[57]-.03)
def _(t,t0,t1): return big("2013","b",12,430,"22.10")(t,t0,t1)
SC.append((T[58],still("2LBeffr7nMw.maxresdefault",1.0,.2,.45,.5))); SC.append((T[60],still("2LBeffr7nMw.maxres2",1.35,.7,.5,.4,0)))
SC.append((T[62],head)); SC.append((T[66],still("H9WD8OG6oI8.hqdefault",1.0,.35,.55,.5)))
SC.append((T[68],still("HNsODud1vBQ.maxres2",1.0,.2,.65,.5,0)))
SC.append((T[70],still("b65_HhnpxeA.maxres3",1.0,.45,.6,.5))); SC.append((T[72],still("HNsODud1vBQ.maxres1",1.0,.45,.55,.5,0)))
SC.append((T[74],head))
SC.append((T[77],vid("b",9.5,1.3,.5,.48,1,1))); SC.append((T[78],vid("a",3.4,1.2,.4,.5,0,1)))
SC.append((T[79],still("dqq6LzAs9qw.maxresdefault",1.0,.3,.7,.5))); SC.append(((T[79]+T[80])/2+.05,still("HJL0qPOee6g.maxres3",1.05,.45,.65,.6,0)))
SC.append((T[80]+.02,still("oM2P6Dr0Esw.maxres3",1.0,.25,.55,.5))); SC.append(((T[80]+T[81])/2,still("VigGs8zwyq0.hq3",1.0,.3,.6,.5,0)))
SC.append((T[81],vid("b",14,1.0,.5,.5,1,1.2))); SC.append((T[82],vid("a",10.6,1.0,.4,.6,0,1.2)))
SC.append((T[83],head))
Q=[neutral(vid("b",14.2,1.25,.5,.47,1,.5)),neutral(vid("a",9.,1.35,.3,.6,0,.5)),neutral(vid("b",6.2,1.6,.5,.48,1,.5)),neutral(vid("a",15.6,1.7,.2,.7,0,.5))]
@scene(C.voice_end+.05)
def _(t,t0,t1):  # real crowd, one step darker on every floodlight clunk, then black
  d=t-t0; k=0 if d<.3 else min(4,1+int((d-.3)/.25)); s0=t0+(0 if k==0 else .3+(k-1)*.25)
  if k==4: return np.zeros((H,W,3),np.uint8)
  return (np.ascontiguousarray(Q[k](t,s0,s0+.3))*[1,.72,.48,.28][k]).astype(np.uint8)
SC.sort(key=lambda s:s[0])
def sec(i): return GR if 12<=i<=45 or i==8 else BL if 47<=i<=73 or i==6 else YE
def wf(F,s,i,dt,act,cx,cy,w,size,key):
  if dt<-.02: return
  k=ease((dt+.02)/.11); sc=(1.55-.55*k)*(1.06 if act else 1); blit(F,text(s,w,size,sec(i) if key else (255,255,255),12,1,5,(8,8,10)),cx,yalign(s,w,size,cy),sc,0,cl((dt+.03)/.05))
ST=dict(w="ExtraBold",size=100,gap=30,lh=134,y=1450,f=wf,maxw=840)
def frame(n):
  t=n/30; k=max(i for i,s in enumerate(SC) if s[0]<=t+1e-6); t1=SC[k+1][0] if k+1<len(SC) else C.dur
  F=np.ascontiguousarray(SC[k][1](t,SC[k][0],t1)); return caps(F,C,t,ST)
def events():
  E=[(T[0]-.05,"impact",1.0),(.1,"riser",.55)]
  hs=[s[0] for s in SC[1:] if s[1] is not head]
  for k,x in enumerate(hs): E.append((x-.09,"whoosh",.42 if x>T[6] else .3))
  for i in(6,17,49,70): E.append((T[i],"bass",.8))
  for x in(T[22]-.05,T[38],T[43],T[55]-.03,T[57]-.03,T[19]): E+=[(x,"impact",.85)]
  for i in(25,40,58,79): E.append((T[i],"shutter",.6))
  E+=[(T[22]-1.1,"riser",.35),(T[74]-.4,"riser",.6),(T[77],"impact",.9),(C.voice_end+.05,"impact",1.0)]
  for k in range(4): E.append((C.voice_end+.35+k*.25,"clunk",.6))
  return E
