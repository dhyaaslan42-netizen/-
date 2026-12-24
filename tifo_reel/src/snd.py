import numpy as np,subprocess
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,sosfiltfilt,fftconvolve
from tl import *
SR=48000; N=int(END*SR); r=np.random.default_rng(7)
def flt(x,k,f,o=2): return sosfilt(butter(o,f,k,fs=SR,output="sos"),x)
lp=lambda x,f,o=2:flt(x,"low",f,o); hp=lambda x,f,o=2:flt(x,"high",f,o); bp=lambda x,a,b,o=2:flt(x,"band",[a,b],o)
def tt(d): return np.arange(int(d*SR))/SR
def put(b,s,t,g=1,p=0):
    i=int(round(t*SR)); 
    if i<0: s=s[-i:]; i=0
    n=min(len(s),N-i)
    if n<=0: return
    b[0,i:i+n]+=s[:n]*g*np.cos((p+1)*np.pi/4)*1.414; b[1,i:i+n]+=s[:n]*g*np.sin((p+1)*np.pi/4)*1.414
def ir(sec,dec,cut):
    t=tt(sec); o=[lp(r.normal(0,1,len(t))*np.exp(-t*dec),cut) for _ in "lr"]; return [x/np.sqrt((x**2).sum()) for x in o]
HALL=ir(3.2,2.0,4500)
def verb(b,w): return b+w*np.stack([fftconvolve(b[c],HALL[c])[:N] for c in (0,1)])
hz=lambda m:440*2**((m-69)/12)
def string(m,d,br=1200,att=.5,rel=.8):
    t=tt(d+rel); s=0
    for det in (-.09,-.03,.04,.1):
        vib=1+.0022*np.sin(2*np.pi*(4.8+r.random())*t+r.random()*6)
        ph=np.cumsum(hz(m+det)*vib)/SR+r.random(); s=s+2*(ph%1)-1
    s=lp(s/4,br); return s*np.minimum(1,t/att)*np.clip((d+rel-t)/rel,0,1)
def piano(m,d=3,v=1):
    t=tt(d); f=hz(m); s=sum(np.sin(2*np.pi*f*k*np.sqrt(1+.0004*k*k)*t)*np.exp(-t*(1.1+.6*k))/k**1.5 for k in range(1,8))
    return v*(s*np.minimum(1,t/.004)+lp(r.normal(0,1,len(t)),1500)*np.exp(-t*90)*.05)
def pluck(m,d=.4,br=1500):
    t=tt(d); return lp(2*((hz(m)*t)%1)-1,br)*np.exp(-t*11)*np.minimum(1,t/.004)
def taiko(v=1,f=58):
    t=tt(1.2); return v*(np.sin(2*np.pi*np.cumsum(f+50*np.exp(-t*28))/SR)*np.exp(-t*5)+lp(r.normal(0,1,len(t)),1200)*np.exp(-t*45)*.5)
def boom(v=1,d=3.2):
    t=tt(d); s=np.sin(2*np.pi*np.cumsum(30+55*np.exp(-t*8))/SR)*np.exp(-t*1.5)+.6*lp(r.normal(0,1,len(t)),500)*np.exp(-t*9)+.12*hp(r.normal(0,1,len(t)),2500)*np.exp(-t*26)
    return np.tanh(1.5*s)*v
def whoosh(d=.7,lo=300,hi=3500):
    n=int(d*SR); x=r.normal(0,1,n); out=np.zeros(n); w=1024; win=np.hanning(2*w)
    for i in range(0,n-2*w,w):
        k=i/n; f=lo+(hi-lo)*np.sin(np.pi*k)**1.5; out[i:i+2*w]+=bp(x[i:i+2*w],f*.6,f*1.6,1)*win
    k=np.arange(n)/n; return out*np.sin(np.pi*k**1.4)**2*1.3
def riser(d):
    t=tt(d); k=t/d; return (np.sin(2*np.pi*np.cumsum(70*2**(2.6*k))/SR)*.4+bp(r.normal(0,1,len(t)),900,6000)*.5)*k**2.6
def shutter():
    t=tt(.16); c=hp(r.normal(0,1,len(t)),1800); return c*(np.exp(-t*130)+.7*np.exp(-np.maximum(0,t-.07)*110)*(t>.07))*.6
def crowd(d,chant=False):
    t=tt(d); n=len(t); base=bp(r.normal(0,1,n),350,1500,1)+.5*bp(r.normal(0,1,n),1500,3200,1)
    mod=1+.35*np.interp(t,np.arange(0,d+1,.35),r.normal(0,1,len(np.arange(0,d+1,.35)))); s=base*np.clip(mod,.3,2)
    v=0
    for _ in range(70 if chant else 24):
        f=r.uniform(110,260); g=np.interp(t,np.arange(0,d+1,.5),r.normal(0,.03,len(np.arange(0,d+1,.5)))); v=v+np.sin(np.pi*((np.cumsum(f*(1+g))/SR+r.random())%1))**9
    v=bp(v-np.mean(v),450,1100,1); return s/np.std(s)*.6+v/np.std(v)*(.8 if chant else .35)
def fade(x,a,b):
    x=x.copy(); n=int(a*SR); m=int(b*SR); x[:n]*=np.linspace(0,1,n)**1.5; x[-m:]*=np.linspace(1,0,m)**1.5; return x
mus=np.zeros((2,N)); sfx=np.zeros((2,N))
# ---- music: D minor, 96 bpm
B=.625
def chord(ms,t,d,g,br,att=.6):
    for j,m in enumerate(ms): put(mus,string(m,d,br,att),t,g/len(ms)**.5,(j/(len(ms)-1)-.5)*1.1)
t=tt(30.2); dr=(np.sin(2*np.pi*36.7*t)+.5*np.sin(2*np.pi*73.4*t+1))*np.minimum(1,t/1.5); put(mus,dr*(.8+.2*np.sin(t*.9)),0,.16)
chord([38,50,57,65],0,5.4,.20,500,1.2); chord([34,50,58,65],5.5,5.8,.20,650); chord([43,50,58,62],11.4,5.1,.22,750); chord([45,49,57,64],16.6,4.1,.24,900); chord([38,53,57,65],20.8,4.7,.27,1100)
chord([34,50,53],25.6,2.0,.17,500); chord([33,45,49,52,57],27.6,2.3,.26,1300,1.4)
for i,(m,ts) in enumerate([(74,.2),(77,1.45),(76,2.7),(69,5.6),(74,6.85),(77,8.1)]): put(mus,piano(m,3.5),ts,.10,.3)
arp=[38,50,53,57,50,53]; k=0; T=8.75
while T<25.4:
    root={0:34,1:43,2:45,3:38}[0 if T<11.4 else 1 if T<16.6 else 2 if T<20.8 else 3]
    off=[0,12,15 if root in(38,43) else 16,19,12,24][k%6]; lev=.05+.09*(T-8.75)/17
    put(mus,pluck(root+off,.4,700+900*(T-8.75)/17),T,lev,.4*(-1)**k); k+=1; T+=B/2
for i in range(14):
    T=16.7+i*B
    if T<25.5: put(sfx if 0 else mus,taiko(.5+.5*(i%4==0)),T,.17,-.15+.3*(i%2))
# reveal
for (ms,t0,d) in [([26,38,50,57,62,65,69],REV,2.55),([22,34,50,58,62,65,70],32.9,2.1),([31,43,55,58,62,67],34.95,1.7),([33,45,52,57,61,64,69],36.62,1.5)]: chord(ms,t0,d,.42,2300,.09)
for i,m in enumerate([81,77,79,76,74,77,81,82,81]): put(mus,string(m,.8,3200,.12,.7),REV+.6+i*.78,.085,.2)
for i in range(12): put(mus,taiko(1 if i%2==0 else .6,54 if i%4 else 46),REV+i*B,.26,-.2+.4*(i%2))
# ending
for (ms,t0,d) in [([34,46,53,58,62],38.2,3.0),([29,41,53,57,60],41.2,2.5),([38,50,57,62,65],43.7,2.5)]: chord(ms,t0,d,.21,950,.7)
for m,ts in [(74,38.35),(77,39.0),(81,39.6),(79,40.5),(77,41.3),(72,42.1),(76,42.9),(77,43.75),(74,44.6),(69,45.2)]: put(mus,piano(m,3.2),ts,.13,.25)
mus=verb(mus,.45)
g=np.ones(N); a,b=int(30.12*SR),int((REV-.004)*SR); g[a:b]=0; g[a-3000:a]=np.linspace(1,0,3000); mus*=g; mus[:,-int(.9*SR):]*=np.linspace(1,0,int(.9*SR))**1.5
# ---- sfx tied to cuts
put(sfx,boom(.8),.0,.34)
for c,n in CUTS:
    if n in("aerial","night","d9e1","staad","duel","k1","f995","spidey","derby","stadium"): put(sfx,whoosh(.62),c-.36,.17,r.uniform(-.5,.5))
for c in (1.30,12.30): put(sfx,shutter(),c,.22,.2)
for c,v in ((3.90,.9),(7.12,.55),(16.68,.6),(18.80,.55),(36.62,.7)): put(sfx,boom(v,2.4),c,.36)
put(sfx,riser(2.5),27.66,.36); put(sfx,boom(1.0,4),REV,.85); put(sfx,taiko(1,40),REV,.6)
put(sfx,whoosh(.5)[::-1],29.75,.16)
for c in (38.72,39.0): put(sfx,whoosh(.4),c-.2,.08,-.6 if c<39 else .6)
cr=np.zeros((2,N))
for t0,d,gn,ch in ((1.5,4.0,.055,0),(8.4,2.0,.045,0),(12.2,2.3,.05,0),(16.6,9.1,.055,0),(REV+.05,6.4,.12,1),(36.4,2.3,.06,0),(44.3,1.85,.04,0)):
    for p in(-.8,.8): put(cr,fade(crowd(d,ch),.5,.7),t0,gn,p)
sfx=verb(sfx,.22)+verb(cr,.5); sfx[:,a:b]*=.0; sfx[:,-int(.6*SR):]*=np.linspace(1,0,int(.6*SR))
# ---- voice
_,v=wavfile.read("a/den.wav"); wavfile.write("a/v0.wav",SR,v)
ch="highpass=f=75:p=2,equalizer=f=230:t=q:w=1.0:g=-2,equalizer=f=450:t=q:w=1.2:g=-1.5,equalizer=f=3200:t=q:w=0.9:g=3,highshelf=f=7500:g=4,deesser=i=0.35:m=0.5:f=0.5,acompressor=threshold=-24dB:ratio=2.6:attack=8:release=140:knee=6:makeup=3,loudnorm=I=-16:TP=-2:LRA=7:linear=false,aresample=48000"
subprocess.run(["ffmpeg","-v","error","-y","-i","a/v0.wav","-af",ch,"-c:a","pcm_f32le","a/v1.wav"],check=True)
_,v=wavfile.read("a/v1.wav"); v=v if v.ndim==1 else v[:,0]; v=np.pad(v,(0,max(0,N-len(v))))[:N].astype(float)
env=np.sqrt(np.maximum(0,sosfiltfilt(butter(1,3,"low",fs=SR,output="sos"),v**2))); duck=1-.55*np.clip(env/.09,0,1)
# carve vocal band out of the bed
def carve(x): return x-.42*np.stack([sosfiltfilt(butter(1,[900,3800],"band",fs=SR,output="sos"),c) for c in x])
M=carve(mus)*duck; X=.5*sfx*(1-.45*np.clip(env/.09,0,1))
rm=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9)
sp=env>.04; M*=10**((rm(v[sp])-15.5-rm(M[:,sp]))/20); 
tm=np.arange(N)/SR; dip=np.interp(tm,[REV+.12,REV+.5,34.4,34.7,37.9,38.4],[1,.40,.40,.26,.26,1]); M*=dip; X*=dip
for c in (0,1): X[c]-=.5*sosfiltfilt(butter(1,[700,3500],"band",fs=SR,output="sos"),X[c])*(tm>REV+.15)*(tm<38)
print("voice",rm(v[sp]).round(1),"music",rm(M[:,sp]).round(1),"sfx",rm(X[:,sp]).round(1),"sfx@rev",rm(X[:,int(REV*SR):int((REV+1)*SR)]).round(1))
mix=np.stack([v,v])+M+X; wavfile.write("a/mix.wav",SR,(mix.T).astype("f4")); wavfile.write("a/bed.wav",SR,((M+X).T).astype("f4"))
subprocess.run(["ffmpeg","-v","error","-y","-i","a/mix.wav","-af","volume=-1.6dB,alimiter=limit=0.82:attack=3:release=60:level=false","-ar","48000","-c:a","pcm_s16le","a/final.wav"],check=True)
print(subprocess.run("ffmpeg -hide_banner -i a/final.wav -af ebur128=peak=true:framelog=quiet -f null - 2>&1 | grep -E 'I:|LRA:|Peak:'",shell=True,capture_output=True,text=True).stdout)
