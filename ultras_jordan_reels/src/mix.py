import sys,importlib,numpy as np,soundfile as sf,subprocess
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.ndimage import uniform_filter1d
v=int(sys.argv[1]);M=importlib.import_module(f"v{v}");C=M.C;SR=48000;N=int((C.n/30)*SR);R=np.random.default_rng(7+v)
def flt(x,f,k="low",o=4): return sosfilt(butter(o,f,k,fs=SR,output="sos"),x,axis=0)
def tt(d): return np.arange(int(d*SR))/SR
def st(x,p=0): 
  if x.ndim==2:return x
  return np.stack([x*np.cos((p+1)*np.pi/4),x*np.sin((p+1)*np.pi/4)],1)*1.2
def put(B,x,t,g=1,p=0):
  x=st(x,p);i=int(t*SR)
  if i<0:x=x[-i:];i=0
  n=min(len(x),len(B)-i)
  if n>0:B[i:i+n]+=x[:n]*g
def rev(x,d=2.2,mix=.3,lp=5000):
  t=tt(d);ir=R.normal(0,1,(len(t),2))*np.exp(-t*4.5/d)[:,None];ir=flt(ir,lp);ir/=np.sqrt((ir**2).sum(0))
  w=np.stack([fftconvolve(x[:,c],ir[:,c])[:len(x)] for c in(0,1)],1);return x*(1-mix)+w*mix
hz=lambda m:440*2**((m-69)/12)
def env(t,a,d): return np.minimum(1,t/a)*np.exp(-np.maximum(0,t-a)/d)
nz=lambda d:R.normal(0,1,int(d*SR))
# ---------- effects
def sfx(k):
  if k=="shutter":
    a=np.zeros(int(.22*SR))
    for o,g,f in((0,.9,(1800,9000)),(.012,.5,(900,4000)),(.085,.75,(1400,7000)),(.1,.35,(500,2500))):
      x=flt(nz(.03),f,"band")*np.exp(-tt(.03)*170);i=int(o*SR);a[i:i+len(x)]+=x*g
    return a*1.3
  if k in("boom","impact","bass"):
    d={"boom":2.2,"impact":1.8,"bass":.9}[k];t=tt(d);f=38+(70 if k!="bass" else 45)*np.exp(-t*16);x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*(2.6 if k!="bass" else 4.5))
    x=np.tanh(x*1.8)*.8
    if k!="bass": x+=flt(nz(d),900 if k=="boom" else 3200)*np.exp(-t*(7 if k=="boom" else 11))*(.5 if k=="boom" else .9)
    return x
  if k in("whoosh","swish"):
    d=.42 if k=="whoosh" else .3;t=tt(d);x=nz(d);e=np.sin(np.pi*(t/d)**.7)**2;lo=flt(x,(300,1400),"band");hi=flt(x,(1500,7000),"band");s=(t/d);p=np.sin(np.pi*s)
    return np.stack([(lo*(1-s)+hi*p*.6)*e*(1.1-s),(lo*(1-s)+hi*p*.6)*e*(.1+s)],1)*1.5
  if k=="riser": 
    d=1.1;t=tt(d);x=flt(nz(d),(700,6000),"band")*(t/d)**2.5*.6+.25*np.sin(2*np.pi*np.cumsum(180+500*(t/d)**2)/SR)*(t/d)**3;x[-240:]*=np.linspace(1,0,240);return x
  if k=="paper":
    d=.38;t=tt(d);e=np.abs(flt(nz(d),30))*18;return flt(nz(d),(1200,8000),"band")*np.clip(e,0,1)*np.sin(np.pi*(t/d)**.6)*.8
  if k=="stamp":
    t=tt(.5);return np.sin(2*np.pi*np.cumsum(60+120*np.exp(-t*60))/SR)*np.exp(-t*14)*1.1+flt(nz(.5),2500)*np.exp(-t*45)*1.1
  if k in("tick","tick2"):
    t=tt(.12);f=2400 if k=="tick" else 1250;return np.sin(2*np.pi*f*t)*np.exp(-t*(120 if k=="tick" else 45))*.6+flt(nz(.12),4000,"high")*np.exp(-t*260)*.5
  if k=="pin":
    t=tt(.5);return (np.sin(2*np.pi*880*t)*.5+np.sin(2*np.pi*1320*t)*.3)*np.exp(-t*13)+np.sin(2*np.pi*90*t)*np.exp(-t*22)*.8
  if k=="scan":
    d=.6;t=tt(d);return np.sin(2*np.pi*np.cumsum(500+900*t/d)/SR)*(np.sin(2*np.pi*22*t)>0)*np.sin(np.pi*t/d)*.22
  if k=="projector":
    d=C.pre+.1;x=np.zeros(int(d*SR));c=flt(nz(.02),(900,5000),"band")*np.exp(-tt(.02)*200)
    for i in range(int(d*20)):
      j=int(i/20*SR);n=min(len(c),len(x)-j);x[j:j+n]+=c[:n]*(.7+.3*(i%2))
    return x*np.linspace(1,.4,len(x))*.8
  if k=="clunk":
    t=tt(.5);return flt(nz(.5),1400)*np.exp(-t*30)*1.4+np.sin(2*np.pi*72*t)*np.exp(-t*12)*.9
  if k=="drone":
    d=3.4;t=tt(d);return (np.sin(2*np.pi*55*t)+.5*np.sin(2*np.pi*55.7*t)+.3*np.sin(2*np.pi*110.4*t))*np.sin(np.pi*t/d)**.7*.5
# ---------- score
Mx=np.zeros((N,2));L=N/SR
def pad(notes,t,d,g,cut=900,a=1.5,det=.006):
  x=tt(d);o=np.zeros((len(x),2));e=np.clip(x/a,0,1)*np.clip((d-x)/a,0,1)
  for n in notes:
    for c in(0,1):
      for dv in(-det,0,det*1.3):
        f=hz(n)*(1+dv*(1 if c else -1));ph=R.random();s=2*((f*x+ph)%1)-1;o[:,c]+=s
  o=flt(o,cut)*e[:,None]/len(notes)/3;put(Mx,o,t,g)
def piano(n,t,g,d=3.5):
  x=tt(d);f=hz(n);s=sum(np.sin(2*np.pi*f*h*(1+.0004*h*h)*x)*np.exp(-x*(1.1+h*.8))/h**1.3 for h in range(1,8));put(Mx,s*np.minimum(1,x/.004),t,g,R.uniform(-.4,.4))
def drum(t,g,f0=62,dec=7,ns=.35,p=0):
  x=tt(.9);s=np.sin(2*np.pi*np.cumsum(f0+f0*1.6*np.exp(-x*32))/SR)*np.exp(-x*dec)+ns*flt(nz(.9),1800)*np.exp(-x*32);put(Mx,np.tanh(s*1.5),t,g,p)
if v==1:
  ch=[(38,45,50,53),(34,41,50,53),(36,43,48,55),(33,45,49,52)];D=5.4;t=0;i=0
  while t<L: pad(ch[i%4],t,D+1.6,.34,620+60*min(i,6),1.6);pad([ch[i%4][0]-0],t,D+1.6,.4,170,1.2);pad([n+24 for n in ch[i%4][2:]],t+1,D,.055,2600,2.2);t+=D;i+=1
  mel=[74,None,69,77,None,76,None,69,72,None,74,None,65,None,69,None];b=1.35/2*2
  for k in range(int(L/1.35)):
    n=mel[k%len(mel)]
    if n and k*1.35>1.0: piano(n,k*1.35,.085)
  for k in range(int(L/1.35*2)):
    tm=k*.675
    if tm>M.T[12]: drum(tm,.17 if k%2==0 else .09,44,8,.08)
  Mx=rev(Mx,3.2,.42,4200)
if v==2:
  B=60/112;bar=4*B;ch=[(38,50,53,57),(34,46,53,58),(41,48,53,57),(36,48,52,55)];s0=C.pre-.05;i=0
  while s0+i*bar<C.voice_end+.1:
    t=s0+i*bar;full=min(1,.55+i*.03);lv=0 if i<1 else 1
    c=ch[(i//1)%4];pad(c,t,bar+.12,.24*full,1100+90*i,.06);pad([c[0]],t,bar+.1,.34,240,.04)
    for q in range(4):
      drum(t+q*B,.42*full,54,7,.4)
      if q%2: x=tt(.25);put(Mx,flt(nz(.25),(900,5200),"band")*np.exp(-x*24),t+q*B,.30*full)   # stand claps
    for q in(1.5,2.75,3.25,3.5,3.75): 
      if i%2 or q>3: drum(t+q*B,.26*full,88+6*q,10,.3,.5-(q%1))
    if i>=6:
      for q in range(8): x=tt(.06);put(Mx,flt(nz(.06),7000,"high")*np.exp(-x*70),t+q*B/2,.10,(-1)**q*.5)
    if i%2==0 and i: # brass stab
      x=tt(.7)
      for n in(c[1]+12,c[2]+12,c[3]+12):
        s=flt(2*((hz(n)*x)%1)-1,2300)*np.minimum(1,x/.02)*np.exp(-x*3.2);put(Mx,s,t,.075*full,R.uniform(-.5,.5))
    i+=1
  pad((38,45,50),C.voice_end,1.7,.4,500,.05);Mx=rev(Mx,1.6,.2,6500)
if v==3:
  B=60/104;s16=B/4;root=[38,38,41,36,34,34,33,36];pat=[0,12,7,12,0,12,8,7,0,12,7,14,12,7,5,7]
  k=0;t=C.pre-.05
  while t<C.voice_end:
    b=k//16;r=root[(b)%8];x=tt(.2);f=hz(r+pat[k%16]);ac=1 if k%4==0 else .62
    s=flt(np.sign(np.sin(2*np.pi*f*x))*.5+2*((f*x)%1)-1,500+700*(.5+.5*np.sin(k*.05))+min(k,300)*2)*np.minimum(1,x/.003)*np.exp(-x*16);put(Mx,s,t,.21*ac,(-1)**k*.35)
    if k%4==0: x=tt(.05);put(Mx,flt(nz(.05),(5000,11000),"band")*np.exp(-x*140),t,.16,.3)
    if k%4==2: x=tt(.04);put(Mx,flt(nz(.04),8000,"high")*np.exp(-x*190),t,.10,-.3)
    if k%16==0: pad((r,r+7,r+12,r+15 if r in(38,33) else r+16),t,16*s16+.4,.17,1300,.5);drum(t,.36,46,5,.12)
    if k%16==10: drum(t,.2,58,8,.1)
    if k%32 in(0,6,12): 
      x=tt(1.2);n=r+36+(0,7,12)[(0,6,12).index(k%32)];put(Mx,np.sin(2*np.pi*hz(n)*x)*np.exp(-x*5)*np.minimum(1,x/.003),t,.05,.5)
    k+=1;t+=s16
  pad((38,45,50),C.voice_end,1.6,.3,600,.05);Mx=rev(Mx,2.0,.22,6000)
Mx=flt(Mx,32,"high",2);Mx/=np.abs(Mx).max()+1e-9;Mx=np.tanh(Mx*1.8)
rms=lambda x:np.sqrt((x**2).mean());Mx*=.105/rms(Mx)
# ---------- real terrace sound recorded in the user's own two clips
ca,cb=[sf.read(f"cr_{c}.wav")[0] for c in "ab"];Cr=np.zeros((N,2))
def crowd(src,s,t0,t1,g,fi=.08,fo=.25,echo=0):
  n=int((t1-t0)*SR);i=int(s*SR);x=np.take(src,np.arange(i,i+n)%len(src),axis=0).copy();e=np.minimum(1,np.arange(n)/SR/fi)*np.minimum(1,(n-np.arange(n))/SR/fo);x*=e[:,None]
  if echo:x=rev(x,2.8,echo,3000)
  put(Cr,x,t0,g)
T=C.t
if v==1: crowd(cb,2,0,T[3],.5,.5,.6,.75);crowd(cb,6,T[6],T[8],.6);crowd(ca,12,T[8],T[9],.6);crowd(ca,3,T[17],T[28],.14,.5,.5,.6);crowd(cb,9,T[49],T[62],.14,.5,.5,.6);crowd(cb,9,T[77],T[79],.42);crowd(ca,11,T[79],T[83],.4,.1,.5)
if v==2:
  crowd(cb,1,0,T[6],1.0,.02,.1);crowd(ca,11,0,T[6],.6,.3,.1);crowd(cb,5,T[6]-.05,T[8],.9);crowd(ca,12,T[8],T[9],.9);crowd(ca,0,T[12]-.1,T[28],.5,.15,.4);crowd(ca,9,T[34],T[46],.5,.2,.4);crowd(cb,4,T[47]-.1,T[62],.5,.2,.4);crowd(cb,0,T[66],T[74],.55,.2,.4)
  crowd(cb,8,T[77]-.1,T[83],.75,.2,.6);crowd(ca,11,T[77]-.1,T[83],.45,.2,.6);crowd(cb,3,C.voice_end-.4,L,1.0,.5,.9,.4)
if v==3: crowd(cb,4,T[6]-.05,T[8],.55);crowd(ca,12,T[8],T[9],.55);crowd(ca,5,T[17],T[25],.12,.4,.4);crowd(ca,5,T[36],T[46],.12,.4,.4);crowd(cb,5,T[49],T[62],.13,.4,.4);crowd(cb,7,T[79],T[83],.4,.2,.4)
Fx=np.zeros((N,2));cache={}
for t,k,g in M.events():
  x=sfx(k)
  put(Fx,x,t,g*{"shutter":.30,"boom":.34,"impact":.38,"bass":.36,"whoosh":.26,"swish":.2,"riser":.26,"paper":.30,"stamp":.34,"tick":.14,"tick2":.2,"pin":.2,"scan":.28,"projector":.28,"clunk":.34,"drone":.3}[k],R.uniform(-.25,.25) if k not in("boom","impact","bass") else 0)
Fx=rev(Fx,1.4,.12)
V=np.zeros((N,2));vo=sf.read(f"v{v}.wav")[0];vo=vo if vo.ndim==1 else vo[:,0];i=int(C.pre*SR);n=min(len(vo),N-i);V[i:i+n]+=vo[:n,None]
e=np.sqrt(uniform_filter1d((V[:,0]**2),int(.12*SR)));e=uniform_filter1d(np.clip(e/.05,0,1),int(.18*SR))
duck=lambda db:(10**(-db*e/20))[:,None]
Mx*=duck({1:7,2:7.5,3:7}[v]);Cr*=duck({1:8,2:5,3:8}[v]);Fx*=duck(4)
fade=np.minimum(1,np.arange(N)/SR/.03)*np.minimum(1,(N-np.arange(N))/SR/.5);bed=(Mx*{1:1.0,2:.95,3:.95}[v]+Cr*{1:.5,2:1.1,3:.6}[v]+Fx)*fade[:,None]
act=e>.6;db=lambda x:20*np.log10(rms(x)+1e-9);print(f"V{v}: voice {db(V[act]):.1f} dB | music {db(Mx[act]):.1f} | crowd {db(Cr[act]*.42):.1f} | fx {db(Fx[act]):.1f} | bed total {db(bed[act]):.1f}")
sf.write(f"mix{v}_raw.wav",np.clip((V+bed)*.8,-1,1),SR,subtype="FLOAT")
import re
def lufs(p): return float(re.findall(r"I:\s+(-?[\d.]+) LUFS",subprocess.run(f"ffmpeg -v info -i {p} -af ebur128=framelog=quiet -f null -",shell=True,capture_output=True,text=True).stderr)[-1])
g=-14-lufs(f"mix{v}_raw.wav")
for _ in range(2):
  subprocess.run(f'ffmpeg -v error -y -i mix{v}_raw.wav -af "volume={g}dB,aresample=192000,alimiter=limit=0.84:level=false:attack=4:release=60,aresample=48000" mix{v}.wav',shell=True); g+=-14-lufs(f"mix{v}.wav")
print(v,"final",lufs(f"mix{v}.wav"))
