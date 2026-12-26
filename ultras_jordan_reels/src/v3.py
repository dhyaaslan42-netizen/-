from core import *
C=Cut(3,.6,1.6);T=C.t;SC=[]
AM=(255,176,32);WH=(240,243,247);DM=(140,152,168);GR=(46,204,113);BL=(84,178,255);RD=(255,84,70)
b=lambda c:c[::-1]
def scene(t0):
  def d(f): SC.append((t0,f)); return f
  return d
@functools.lru_cache(1)
def bgim():
  y,x=np.mgrid[:H,:W]; g=np.exp(-(((x-540)/800)**2+((y-760)/900)**2))[...,None]; F=np.array([30,21,15])*(.45+g*.9)
  for k in range(0,W,90): F[:,k]+=9
  for k in range(0,H,90): F[k]+=9
  return F.clip(0,255).astype(np.uint8)
def bg(): return bgim().copy()
def tx(F,s,w,size,x,y,col=WH,al=1,anc="c",rtl=True,sc=1):
  im=text(s,w,size,col,5,.8,rtl=rtl); p=pad_of(5); ww=im.shape[1]-2*p
  if anc=="r": x-=ww/2*sc
  if anc=="l": x+=ww/2*sc
  return blit(F,im,x,y,sc,0,al)
def line(F,p,q,k,col=AM,th=4):
  if k<=0: return
  e=(p[0]+(q[0]-p[0])*k,p[1]+(q[1]-p[1])*k); cv2.line(F,tuple(int(v*8) for v in p),tuple(int(v*8) for v in e),b(col),th,cv2.LINE_AA,3)
def card(F,name,x,y,w,h,dt,z=1,fx0=.4,fx1=.6,fy=.5,fr=(255,255,255),gray=0,dirx=0):
  """clean card with pan & zoom; wipes open"""
  k=ease(dt/.32)
  if k<=0: return
  I=sharp(view(asset(name),w,h,z+.07*dt,fx0+(fx1-fx0)*io(dt/2.2),fy),.5,1.8)
  if gray: I=mono(I,(20,16,14),(245,242,238),1-gray,1.1)
  ww=max(4,int(w*k)); I=I[:,(w-ww)//2:(w-ww)//2+ww]
  x0=int(x-ww/2);y0=int(y-h/2); X0,X1=max(0,x0),min(W,x0+ww); 
  if X1<=X0: return
  sy=F[y0+18:y0+h+30,X0:X1]; sy[:]=(sy*.45).astype(np.uint8)
  F[y0:y0+h,X0:X1]=I[:,X0-x0:X1-x0]; cv2.rectangle(F,(x0,y0),(x0+ww,y0+h),b(fr),3,cv2.LINE_AA)
  # corner brackets
  for cx,cy,dx,dy in((x0-10,y0-10,1,1),(x0+ww+10,y0-10,-1,1),(x0-10,y0+h+10,1,-1),(x0+ww+10,y0+h+10,-1,-1)):
    cv2.line(F,(cx,cy),(cx+34*dx,cy),b(AM),4);cv2.line(F,(cx,cy),(cx,cy+34*dy),b(AM),4)
def disc(F,nm,k,x,y,sc,al=1): 
  L=rgba(asset(f"bl/{nm}_{int(cl(k,1,40)):03d}")); blit(F,L,x,y,sc,0,al)
def slide(prev,cur,k,dirx=1):
  """page push between boards"""
  o=int(W*(1-ease(k)))
  if o<=0: return cur
  F=np.zeros_like(cur); F[:,:W-o]=cur[:,o:] if dirx<0 else cur[:,:W-o]
  return cur
# ---- timeline -------------------------------------------------------------
YRS=[2008,2013,2016,2018]; XS={2008:0,2013:900,2016:1800,2018:2700}
def rail(F,camx,on,y=1190):
  """horizontal ruler scrolling under the cards; right-to-left = time forward (Arabic reading)"""
  cv2.line(F,(0,y),(W,y),b((70,82,98)),6)
  for m in range(-6,60):
    X=540-(m*100-50-camx)
    if -20<X<W+20: cv2.line(F,(int(X),y-12),(int(X),y+12),b((70,82,98)),2)
  for yr,x in XS.items():
    X=540-(x-camx)
    if -300<X<W+300:
      a=yr==on; c=AM if a else DM; cv2.circle(F,(int(X),y),20 if a else 13,b(c),-1,cv2.LINE_AA); 
      if a: cv2.circle(F,(int(X),y),34,b(AM),3,cv2.LINE_AA)
      tx(F,str(yr),"ExtraBold" if a else "Medium",92 if a else 46,X,y+(98 if a else 66),c,rtl=False)
  X=540-(0-camx); 
def stop(year,frm,title,col,cards,logo=None,tag=None):
  """travel along the ruler to a year, then open its evidence cards"""
  def f(t,t0,t1):
    F=bg(); d=t-t0; k=io(d/.5); cam=XS[frm]+(XS[year]-XS[frm])*k; rail(F,cam,year if k>.6 else None)
    d2=d-.3
    for c in cards: card(F,*c[0],d2-c[1],**c[2])
    if d2>0: tx(F,title,"ExtraBold",78,540,300,col,ease(d2/.25),rtl=not title.isascii())
    if tag and d2>.25: tx(F,tag,"Bold",56,540,388,WH,ease((d2-.25)/.25))
    if logo and d2>logo[4]: disc(F,logo[0],(d2-logo[4])*32,logo[1],logo[2],logo[3])
    if d2>0: line(F,(540,1156),(540,1090),ease(d2/.2),AM,4)
    credit(F,cards[0][0][0],1640); return F
  return f
def bl(n,k):
  a=asset(f"bl/{n}_{int(cl(k,1,78)):03d}"); return sharp(cv2.resize(a[...,:3],(W,H),interpolation=cv2.INTER_CUBIC),.3)
@scene(0)
def _(t,t0,t1):
  F=np.ascontiguousarray(bl("map",1+t*30*.80)); d=t-T[3]
  r=(t*.55)%1; y=int(r*H); F[max(0,y-3):y+3]=(F[max(0,y-3):y+3]*.6+np.array(b(AM))*.35).astype(np.uint8)
  if d>0: tx(F,"؟","ExtraBold",430,560,560,AM,ease(d/.25)*.95,sc=1.4-.4*ease(d/.25))
  return F
@scene(T[6]-.05)
def _(t,t0,t1): # split screen: two stands, no crests
  d=t-t0; F=bg(); m=960; k1=ease(d/.28); k2=ease((t-T[8]+.08)/.28)
  A=view(np.asarray(MM["b"][int((3+d)*30)]),W,m,1.15+.05*d,.5,.44); B=view(np.asarray(MM["a"][int((14+d)*30)]),W,m,1.15+.05*d,.5,.62)
  A=sharp(A);B=sharp(B)
  if t>=(T[8]-.08): A=mono(A,(22,16,12),(225,222,218),.15,1,-.1)
  o=int(W*(1-k1)); F[:m,o:]=A[:,:W-o]; 
  if k2>0: o=int(W*(1-k2)); F[m:,:W-o]=B[:,o:]
  cv2.line(F,(0,m),(W,m),b(AM),10); return F
head=lambda t,t0,t1:C.head(round(t*30)); SC.append((T[9],head))
# real coordinates: Amman Intl 31.9851,35.9028 ; King Abdullah II 31.9275,35.9531
@scene(T[12]-.05)
def _(t,t0,t1):
  F=bg(); d=t-t0; z=1+.05*d
  def P(lat,lon): return (540+(lon-35.928)*6200*z, 700-(lat-31.956)*7300*z)
  for k in range(1,6): cv2.circle(F,tuple(int(v) for v in P(31.956,35.928)),int(150*k*z),b((48,58,72)),2,cv2.LINE_AA)
  tx(F,"عمّان","ExtraBold",96,540,300,AM,ease(d/.25)); tx(F,"ملعبا الديربي","Medium",42,540,384,WH,ease((d-.1)/.25))
  a,q=P(31.9275,35.9531),P(31.9851,35.9028); line(F,q,a,ease((d-.25)/.5),(110,124,144),3)
  for p,nm,c,dl in((a,"استاد الملك عبدالله الثاني",GR,.05),(q,"استاد عمّان الدولي",BL,.35)):
    k=ease((d-dl)/.25)
    if k>0:
      y=p[1]-260*(1-k); r=(d*1.3)%1; cv2.circle(F,(int(p[0]),int(p[1])),int(20+90*r),b(tuple(int(v*(1-r)+20*r) for v in c)),3,cv2.LINE_AA)
      cv2.circle(F,(int(p[0]),int(y)),22,b(c),-1,cv2.LINE_AA);cv2.circle(F,(int(p[0]),int(y)),9,(255,255,255),-1,cv2.LINE_AA); tx(F,nm,"Bold",40,cl(p[0],300,W-300),y+62,WH,k)
  return F
SC.append((T[14],head))
SC.append((T[17]-.1,stop(2008,2013,"GREENS",GR,[(("kCkKACxV6hg.hq1",330,730,540,480),.0,dict(z=1.05)),(("UME1R7rg8T0.hq2",800,800,430,560),.45,dict(z=1.0,fy=.3))],("greens",330,960,.62,.9),"إبريل 2008")))
@scene(T[25])
def _(t,t0,t1): # West Asia locator
  F=bg(); d=t-t0; G=json.load(open(S+"geo.json")) if not hasattr(core_geo,"g") else core_geo.g; core_geo.g=G
  z=(1.75-.75*io(d/1.3)); s=27*z; cx,cy=36.6+7.4*(1-1/z)*-0+6.4*io(d/1.3),31.2-1.2*io(d/1.3)
  P=lambda r:np.array([[540+(x-cx)*s*.87,760-(y-cy)*s] for x,y in r])
  for nm,rs in G.items():
    j=nm=="Jordan"
    for r in rs:
      p=(P(r)*8).astype(np.int32); cv2.fillPoly(F,[p],b(AM if j else (40,51,66)),cv2.LINE_AA,3); cv2.polylines(F,[p],True,b((255,226,150) if j else (86,100,120)),3 if j else 2,cv2.LINE_AA,3)
  q=P([(36.6,31.2)])[0]; r=(d*1.2)%1; cv2.circle(F,(int(q[0]),int(q[1])),int(30+190*r),b(tuple(int(v*(1-r)+z0*r) for v,z0 in zip(AM,(18,26,36)))),4,cv2.LINE_AA)
  tx(F,"أول مجموعة ألتراس","ExtraBold",80,540,300,WH,ease(d/.25))
  return F
def core_geo():pass
SC.append((T[31],head))
SC.append((T[36]-.1,stop(2016,2008,"GREEN MEN",GR,[(("AlHd-LoLY04.maxres1",540,740,900,620),0,dict(z=1.12,fx0=.35,fx1=.65))])))
SC.append((T[40],stop(2018,2016,"GREEN KNIGHTS",GR,[(("VigGs8zwyq0.hqdefault",540,700,940,560),0,dict(z=1.0))],("ugk",540,960,.62,.45),"يناير 2018")))
SC.append((T[46],head))
SC.append((T[49]-.05,stop(2013,2018,"ULTRAS AL-FAISALY",BL,[(("Vwcts0Ef9Ek.maxres2",540,700,940,560),0,dict(z=1.0,fx0=.6,fx1=.45))],("uf",540,960,.66,.55))))
@scene(T[55]-.05)
def _(t,t0,t1): # evidence zoom: the date painted on their own banner
  F=bg(); d=t-t0; n="H9WD8OG6oI8.hq1"; card(F,n,540,730,940,620,d+.1,z=1.05+.0*d,fx0=.55,fx1=.6,fy=.6)
  tx(F,"22.10.2013","ExtraBold",128,540,310,AM,ease((d-.05)/.2),rtl=False)
  k=ease((t-T[56])/.3)
  if k>0:
    I=sharp(view(asset(n),760,220,2.6,.80,.955),.6,1.8); y0=1010;w=int(760*k)
    F[y0:y0+220,540-w//2:540-w//2+w]=I[:,380-w//2:380-w//2+w]; cv2.rectangle(F,(540-w//2,y0),(540+w//2,y0+220),b(AM),5)
  return credit(F,n,1640)
@scene(T[58]-.03)
def _(t,t0,t1): 
  F=bg(); d=t-t0; card(F,"ZqtCbT5dbXI.hq3",540,640,940,540,d+.1,z=1.0,fy=.6); 
  tx(F,"الفيصلي × القادسية الكويتي","ExtraBold",68,540,300,WH,ease(d/.2))
  k=ease((t-T[60])/.25); tx(F,"إياب نصف نهائي كأس الاتحاد الآسيوي","Bold",48,540,1000,AM,k); tx(F,"استاد عمّان الدولي","Medium",44,540,1080,WH,ease((t-T[60]-.15)/.25)); return credit(F,"ZqtCbT5dbXI",1640)
@scene(T[62])
def _(t,t0,t1): # comparison board
  F=bg(); d=t-t0; k=ease(d/.4); xl,xr=285,795; y0,y1=470,1290
  yy=lambda yr:y0+(yr-2008)*(y1-y0)/12
  tx(F,"مدرج الوحدات","ExtraBold",56,xr,330,GR,k); tx(F,"مدرج الفيصلي","ExtraBold",56,xl,330,BL,ease((d-.15)/.3)); 
  line(F,(540,400),(540,1310),k,(60,72,88),3)
  for i,(yr,nm) in enumerate(((2008,"GREENS"),(2016,"GREEN MEN"),(2018,"GREEN KNIGHTS"))):
    q=ease((d-.15-i*.22)/.25); y=yy(yr) 
    if q>0: cv2.circle(F,(xr+190,int(y)),14,b(GR),-1,cv2.LINE_AA); tx(F,nm,"Bold",42,xr-20,y-8,WH,q,rtl=False); tx(F,str(yr),"Medium",38,xr-20,y+42,DM,q,rtl=False)
  q=ease((d-.5)/.25); ys=yy(2013)
  if q>0:
    cv2.circle(F,(xl-190,int(ys)),14,b(BL),-1,cv2.LINE_AA); tx(F,"2013","Medium",40,xl+10,ys-58,DM,q,rtl=False)
    g=io((t-T[66])/max(.5,T[70]-T[66])); line(F,(xl-190,ys),(xl-190,y1+20),g,BL,12); tx(F,"UF13","ExtraBold",104,xl+10,ys+30,WH,q,rtl=False)
  if t>T[70]: disc(F,"uf",(t-T[70])*34,xl+20,1110,.60)
  return F
SC.append((T[74],head))
@scene(T[77]-.05)
def _(t,t0,t1): # three judged criteria, split in three
  F=bg(); it=((T[79]-.05,"التيفو","dqq6LzAs9qw.maxresdefault","HJL0qPOee6g.maxres3",.45,.5),(T[80]-.02,"الأغاني","oM2P6Dr0Esw.maxres3","VigGs8zwyq0.hq3",.4,.5),(T[81]-.02,"الـ90 دقيقة","2LBeffr7nMw.maxres1","-bXexQBXFJg.maxres1",.5,.5))
  h=330
  for i,(ts,nm,a,q,fa,fb) in enumerate(it):
    y=420+i*(h+30); d=t-ts; on=d>0; dd=t-t0
    for x,n,f in((275,a,fa),(805,q,fb)):
      I=view(asset(n),510,h,1.05+.04*dd,f,.5); 
      if not on: I=(mono(I,(20,15,12),(120,116,110),0)*.6).astype(np.uint8)
      o=int(120*(1-ease((dd-i*.06)/.25))); xx=x-255; y_=y-h//2+o; F[y_:y_+h,xx:xx+510]=I
    cv2.line(F,(540,y-h//2),(540,y+h//2),b(AM),6)
    if on: tx(F,nm,"ExtraBold",96,540,y,WH,ease(d/.15),sc=1.3-.3*ease(d/.2)); cv2.rectangle(F,(20,y-h//2),(1060,y+h//2),b(AM),5)
  return F
SC.append((T[83],head))
@scene(C.voice_end+.05)
def _(t,t0,t1):
  F=bg(); d=t-t0; cam=2700+1100*io(d/.6); rail(F,cam,None); X=540-(3700-cam)
  cv2.circle(F,(int(X),1190),20,b(AM),-1,cv2.LINE_AA); tx(F,"الجزء الثاني","ExtraBold",88,X,1300,AM); tx(F,"؟","ExtraBold",480,X,720,WH,ease((d-.3)/.3)); 
  return (F*(1-io((d-1.25)/.3))).astype(np.uint8)
SC.sort(key=lambda s:s[0])
def wf(F,s,i,dt,act,cx,cy,w,size,key):
  y=yalign(s,w,size,cy); said=dt>-.02
  blit(F,text(s,w,size,(AM if key else WH) if said else (150,158,170),9,1),cx,y,1,0,1 if said else .62)
  if act and said: 
    f=font(w,size); ww=f.getlength(s,direction="rtl",language="ar"); k=ease(dt/.15); X=int(cx+ww/2); cv2.line(F,(X,int(cy+62)),(int(X-ww*k),int(cy+62)),b(AM),6,cv2.LINE_AA)
ST=dict(w="Bold",size=76,gap=24,lh=126,y=1478,f=wf)
def frame(n):
  t=n/30; k=max(i for i,s in enumerate(SC) if s[0]<=t+1e-6); t1=SC[k+1][0] if k+1<len(SC) else C.dur
  s0=SC[k][0]; F=np.ascontiguousarray(SC[k][1](t,s0,t1)); d=t-s0
  if k and SC[k][1] is not head and SC[k-1][1] is not head or (k and SC[k][1] is head): pass
  if k and d<.2 and not(SC[k][1] is head and SC[k-1][1] is head):  # vertical blind wipe with amber edge
    P=np.ascontiguousarray(SC[k-1][1](s0-.001,SC[k-1][0],s0)); x=int(W*(1-io((d+.033)/.2))); F=F.copy(); F[:,:x]=P[:,:x]
    if 0<x<W: F[:,max(0,x-5):x+5]=b(AM)
  return caps(F,C,t,ST)
def events():
  E=[(0,"drone",.8),(.5,"scan",.5),(T[3],"tick2",.8),(T[3],"boom",.7),(.6+39/30*1.0,"pin",.7)]
  for k,s in enumerate(SC[1:]): 
    if s[1] is not head: E.append((s[0]-.05,"swish",.6))
  for i in(17,36,40,49): 
    for j in range(6): E.append((T[i]-.05+j*.075,"tick",.5))
    E.append((T[i]+.45,"pin",.7))
  E+=[(T[12]+.1,"pin",.8),(T[12]+.4,"pin",.8),(T[17]+.35,"shutter",.7),(T[17]+.8,"shutter",.6),(T[25],"boom",.6),(T[36]+.25,"shutter",.7),(T[40]+.35,"shutter",.7),(T[49]+.3,"shutter",.7),(T[55],"boom",.7),(T[56],"scan",.6),(T[57],"tick2",.7),(T[58]+.05,"shutter",.7),(T[60],"pin",.6)]
  for j in range(3): E.append((T[62]+.2+j*.22,"pin",.55))
  E+=[(T[66],"scan",.45),(T[70],"tick2",.7),(T[79]-.05,"pin",.8),(T[80],"pin",.8),(T[81],"pin",.8),(T[74]-.2,"riser",.35),(C.voice_end+.35,"boom",.9),(C.voice_end+.35,"tick2",.7)]
  return E
