from core import *
C=Cut(1,.9,1.5); T=C.t; EV=[]
ICE=(110,190,255)
def desk(n):
  global _D
  try: d=_D
  except NameError:
    r=np.random.default_rng(5); g=cv2.GaussianBlur(r.normal(0,1,(H,W)).astype(np.float32),(0,0),1.2)*7+cv2.GaussianBlur(r.normal(0,1,(H,W)).astype(np.float32),(0,0),60)*260
    b=np.zeros((H,W,3),np.float32)+np.array([52,30,16]); b+=g[...,None]*.6
    yy,xx=np.mgrid[:H,:W]; L=np.exp(-(((xx-540)/620)**2+((yy-820)/820)**2)); d=_D=(b*(L[...,None]*1.5+.12)).clip(0,255)
  fl=1+.05*math.sin(n*.9)+.03*math.sin(n*2.3)
  return (d*fl).clip(0,255).astype(np.uint8)
@functools.lru_cache(40)
def printed(name,w,h,z=1,fx=.5,fy=.5,mix=.38,b=26,flip=False):
  a=asset(name); a=view(a,w,h,z,fx,fy); a=a[:,::-1] if flip else a
  a=mono(a,(46,24,12),(250,240,226),mix,1.12,.02); p=np.zeros((h+2*b+34,w+2*b,3),np.uint8)+np.array([206,214,216],np.uint8); p[b:b+h,b:b+w]=a
  r=np.random.default_rng(len(name)); p=(p+cv2.GaussianBlur(r.normal(0,1,p.shape[:2]).astype(np.float32),(0,0),1)[...,None]*6).clip(0,255)
  al=np.ones(p.shape[:2],np.float32); q=60; P=np.pad(p,((q,q),(q,q),(0,0))); A=np.pad(al,q); sh=cv2.GaussianBlur(np.roll(A,(22,12),(0,1)),(0,0),20)*.75
  o=A+sh*(1-A); return np.dstack([P*(A/np.maximum(o,1e-4))[...,None],o]).astype(np.float32)
def tape(F,x,y,rot,al=1):
  im=np.zeros((46,170,4),np.float32); im[...,:3]=(175,200,206); im[...,3]=.55; blit(F,im,x,y,1,rot,al)
def stamp(F,s,x,y,dt,size=190,rot=-7,col=(235,60,52)):
  if dt<0: return
  k=ease(dt/.16); im=text(s,"ExtraBold",size,col,8,.6); blit(F,im,x,y,1.7-.7*k,rot,cl(dt/.08)*.94)
def label(F,s,x,y,dt,size=40,col=(200,222,245)):
  if not s.isascii():
    if dt>0: blit(F,text(s,'Medium',size,col,6),x,y,1,0,ease(dt/.3))
    return
  k=int(cl(dt/.45)*len(s))
  if k>0: blit(F,text(s[:k],"Medium",size,col,6),x,y)
def flash(F,dt,k=.75):
  if 0<=dt<.13: F[:]=(F*(1-k*(1-dt/.13))+255*k*(1-dt/.13)).clip(0,255)
def archive(name,w,h,x,y,rot,t,t0,t1,z=1,fx=.5,fy=.5,mix=.38,tp=True,fr=None):
  """document dropped on the desk; pushes in, then FREEZES at fr"""
  F=desk(int(t*30)); dt=t-t0; tt=min(t,fr) if fr else t
  e=ease(dt/.3); im=printed(name,w,h,z,fx,fy,mix)
  sc=1+.055*(tt-t0); blit(F,im,x,y-(1-e)*900,sc,rot+(1-e)*9+.5*(tt-t0))
  if tp and e>.98: tape(F,x,y-(h/2+34)*sc,rot-3)
  flash(F,dt-.02,.32); 
  if fr: flash(F,t-fr,.5)
  return credit(F,name,1640)
def bl(n,k): 
  a=asset(f"bl/{n}_{int(cl(k,1,{'dossier':48,'map':78,'stadium':66}.get(n,40))):03d}"); return sharp(cv2.resize(a[...,:3],(W,H),interpolation=cv2.INTER_CUBIC),.3)
SC=[]
def scene(t0): 
  def d(f): SC.append((t0,f)); return f
  return d
@scene(0)
def _(t,t0,t1):
  F=np.zeros((H,W,3),np.uint8)+np.array([9,5,3],np.uint8); r=random.Random(int(t*30))
  if r.random()<.35: F[:]=F+r.randrange(4,16)
  x=r.randrange(W); F[:,x:x+2]=60
  if .12<t<.8: g=np.exp(-((np.arange(W)-540)/500)**2)*18*math.sin((t-.12)/.68*math.pi); F[:]=(F+g[None,:,None]).astype(np.uint8)
  return F
@scene(T[0]-.12)
def _(t,t0,t1):  # smoke only, nobody identifiable, no colours
  F=clip("b",7.2+(t-t0)*.8,1.9+.12*(t-t0),.55,.18); F=mono(F,(20,8,2),(235,205,170),.0,1.5,-.16); a=ease((t-t0)/.35); return vig((F*a).astype(np.uint8),.75)
@scene(T[3])
def _(t,t0,t1):
  F=clip("a",10+(t-t0),2.3+.1*(t-t0),.25,.97); F=mono(F,(26,10,3),(235,212,182),0,1.35,-.13); flash(F,t-t0,.5); return vig(F,.7)
def frz(n,ts,z,fx,fy):
  def f(t,t0,t1):
    u=min(t-t0,.14); F=clip(n,ts+u,z+.09*(t-t0),fx,fy); F=mono(F,(40,18,6),(246,232,210),.22,1.25,-.05); flash(F,t-t0-.14,.8); return vig(F,.6)
  return f
SC.append((T[6],frz("b",2.2,1.5,.3,.42))); SC.append(((T[8]-.08),frz("a",14.2,1.35,.3,.6)))
head=lambda t,t0,t1:C.head(round(t*30)); SC.append((T[9],head))
@scene(T[12]-.05)
def _(t,t0,t1):
  F=bl("dossier",1+(t-t0)*30*.86); return mono(vig(F,.35),(40,18,6),(255,244,230),.72,1.1)
@scene(T[17])
def _(t,t0,t1):
  F=archive("rZDW265omGo.hq1",900,650,540,740,-3,t,t0,t1,1.05,.5,.6,fr=T[19]); label(F,"GREENS ULTRAS",540,262,t-T[18],76); return F
@scene(T[20])
def _(t,t0,t1):
  F=archive("rZDW265omGo.hq3",900,720,540,760,2.5,t,t0,t1,1.0,.5,.4,.2,fr=T[23]); stamp(F,"2008",560,1010,t-T[24],300); label(F,"إبريل",540,262,t-T[23],92); return F
@scene(T[25])
def _(t,t0,t1):
  F=desk(int(t*30)); dt=t-t0; im=printed("7sWCdsTv-DM.maxres2",900,560,1.45,.5,.5); e=ease(dt/.3); blit(F,im,540+(1-e)*900,560,1+.03*dt,3+dt*.4)
  L=rgba(asset("L_greens")); d2=t-T[26]
  if d2>0: k=ease(d2/.22); blit(F,L,540,1010,(.44+.02*d2)*(1.5-.5*k),-6*(1-k)-2,cl(d2/.1)); flash(F,d2,.5)
  credit(F,"7sWCdsTv-DM",1640); return F
SC.append((T[28],head))
@scene(T[36])
def _(t,t0,t1):
  F=archive("AlHd-LoLY04.maxres1",900,640,540,740,-2.5,t,t0,t1,1.0,.5,.5,.55,fr=T[38]); label(F,"GREEN MEN",540,262,t-t0,76); stamp(F,"2016",560,1070,t-T[39],250); return F
@scene(T[40])
def _(t,t0,t1): 
  F=archive("Fj0OMFvuFnE.maxresdefault",930,720,540,740,2,t,t0,t1,1.35,.42,.85,.6,fr=T[42]+.1); label(F,"GREEN KNIGHTS",540,262,t-T[41],76); return F
@scene(T[43])
def _(t,t0,t1):
  F=archive("NKirr1rG7gA.maxresdefault",930,620,540,740,-2,t,t0,t1,1.05,.75,.5,.4,fr=T[44]+.1); stamp(F,"2018",560,1080,t-T[45],250); label(F,"يناير",540,262,t-T[44],92); return F
SC.append((T[46],head))
@scene(T[49])
def _(t,t0,t1): 
  F=archive("Vwcts0Ef9Ek.maxresdefault",940,700,540,740,-2,t,t0,t1,1.25,.6,.85,.55,fr=T[51]+.2); label(F,"ULTRAS AL-FAISALY",540,262,t-T[50],70); return F
@scene(T[52])
def _(t,t0,t1):
  F=desk(int(t*30)); dt=t-t0; im=printed("AFmDedOXanY.hq1",820,900,1.0,.5,.4,.5); e=ease(dt/.3); blit(F,im,500-(1-e)*900,700,1+.03*dt,-3)
  L=rgba(asset("L_uf")); d2=dt-.25
  if d2>0: k=ease(d2/.22); blit(F,L,700,960,(.72+.02*d2)*(1.5-.5*k),5,cl(d2/.1)); flash(F,d2,.5)
  return credit(F,"AFmDedOXanY",1640)
@scene(T[55])
def _(t,t0,t1):
  F=archive("H9WD8OG6oI8.hq1",940,660,540,720,1.5,t,t0,t1,1.12,.6,.6,.45,fr=T[56]); stamp(F,"22.10.2013",540,1110,t-T[57]+.25,170,-5); return F
@scene(T[58])
def _(t,t0,t1):
  F=archive("tdv_ETdtH0I.hq1",930,700,540,740,-2.5,t,t0,t1,1.1,.6,.5,.5); 
  d=t-T[60]
  if d>0: F=archive("MiUJc-gCzxA.hqdefault",930,700,540,760,2.5,t,T[60],t1,1.1,.3,.6,.5,fr=T[61]); label(F,"استاد عمّان الدولي",540,262,d,60)
  return F
SC.append((T[62],head))
@scene(T[66])
def _(t,t0,t1): return archive("AFmDedOXanY.hq2",900,760,540,740,2,t,t0,t1,1,.5,.5,.6)
@scene(T[70])
def _(t,t0,t1): 
  F=archive("WDyU5wQBsQQ.hqdefault",930,700,540,740,-2,t,t0,t1,1.1,.4,.8,.6,fr=T[73]); label(F,"UF13",540,262,t-T[72],110); return F
SC.append((T[74],head))
SC.append((T[77],frz("b",9.4,1.25,.6,.5))); SC.append((T[79],frz("a",11.2,1.9,.5,.55))); SC.append((T[80]+.05,frz("b",12.5,1.8,.8,.52)));SC.append((T[81],frz("a",16.4,1.15,.2,.75)))
SC.append((T[83],head))
@scene(C.voice_end+.05)
def _(t,t0,t1):  # the file closes
  F=bl("dossier",34-(t-t0)*30*1.15); F=mono(vig(F,.4),(34,14,4),(240,228,214),.55,1.1); a=1-io((t-t0-.75)/.6); return (F*a).astype(np.uint8)
SC.sort(key=lambda s:s[0])
def wf(F,s,i,dt,act,cx,cy,w,size,key):
  if dt<-.02: return
  k=ease((dt+.02)/.16); blit(F,text(s,w,size,ICE if key else (244,246,248),9,.95),cx,yalign(s,w,size,cy)+(1-k)*14,1,0,k)
ST=dict(w="ExtraBold",size=92,gap=26,lh=124,y=1455,f=wf)
def frame(n):
  t=n/30; k=max(i for i,s in enumerate(SC) if s[0]<=t+1e-6); t1=SC[k+1][0] if k+1<len(SC) else C.dur
  f=SC[k][1]; F=f(t,SC[k][0],t1)
  if f is not head: F=grain(np.ascontiguousarray(F),n,8)
  F=np.ascontiguousarray(F); return caps(F,C,t,ST)
def events():
  E=[(0,"projector",.5),(T[0]-.12,"boom",.9),(T[3],"boom",.5),(T[6]+.14,"shutter",.9),(T[8]+.06,"shutter",.9),(T[12]-.05,"paper",.9),(T[12]+.2,"boom",.5)]
  for i in(17,20,36,40,43,49,55,58,60,66,70): E+=[(T[i],"paper",.7),(T[i]+.03,"shutter",.55)]
  for i in(19,23,38,56,61,73): E.append((T[i],"shutter",.8))
  for x in(T[24],T[39],T[45],T[57]-.25): E.append((x,"stamp",1.0))
  for x in(T[26],T[52]+.25): E+=[(x,"boom",.7),(x,"shutter",.6)]
  E+=[(T[25],"paper",.7),(T[52],"paper",.7),(T[14]-.6,"riser",.35),(T[74]-.9,"riser",.4)]
  for x in(T[77],T[79],T[80]+.05,T[81]): E.append((x+.14,"shutter",.8))
  E+=[(C.voice_end+.05,"paper",.8),(C.voice_end+.75,"boom",1.0)]; return E
