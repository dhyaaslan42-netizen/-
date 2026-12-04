import numpy as np, soundfile as sf, sys
from scipy import signal
SR=48000; D=54.27; N=int(D*SR)
rng=np.random.default_rng(7)
W=sys.argv[1]
voice,_=sf.read(W+'/work/vclean.wav'); voice=voice[:N]; voice=np.pad(voice,(0,N-len(voice)))
def t_(d): return np.arange(int(d*SR))/SR
def lp(x,f,o=2): return signal.sosfilt(signal.butter(o,f,'low',fs=SR,output='sos'),x)
def hp(x,f,o=2): return signal.sosfilt(signal.butter(o,f,'high',fs=SR,output='sos'),x)
def bp(x,a,b,o=2): return signal.sosfilt(signal.butter(o,[a,b],'band',fs=SR,output='sos'),x)
def svf_sweep(x,fc,q=0.7):
    # time-varying state variable bandpass
    y=np.zeros_like(x); lo=bd=0.0
    for i in range(len(x)):
        f=2*np.sin(np.pi*fc[i]/SR); hi=x[i]-lo-q*bd; bd+=f*hi; lo+=f*bd; y[i]=bd
    return y
def ir(dur=2.5,decay=3.0,seed=1,bright=6000):
    r=np.random.default_rng(seed); t=t_(dur)
    L=r.standard_normal(len(t))*np.exp(-t*decay); R=r.standard_normal(len(t))*np.exp(-t*decay)
    L=lp(L,bright); R=lp(R,bright); L[0]=R[0]=0
    return np.stack([L,R],1)/np.sqrt(np.sum(L**2))
def reverb(x,wet=0.35,dur=2.5,decay=3.0,bright=6000,tail=None):
    if x.ndim==1: x=np.stack([x,x],1)
    h=ir(dur,decay,bright=bright); out=np.zeros((len(x)+len(h)-1,2))
    for c in range(2): out[:,c]=signal.fftconvolve(x[:,c],h[:,c])
    dry=np.pad(x,((0,len(h)-1),(0,0)))
    return dry*(1-wet)+out*wet*3
def echo(x,delay=0.28,fb=0.45,n=6):
    if x.ndim==1: x=np.stack([x,x],1)
    d=int(delay*SR); out=np.pad(x,((0,d*n),(0,0)))
    for k in range(1,n+1):
        seg=x*(fb**k); seg=np.stack([lp(seg[:,0],5000-600*k),lp(seg[:,1],5000-600*k)],1)
        if k%2: seg=seg[:,::-1]
        out[d*k:d*k+len(x)]+=seg
    return out
def st(x): return x if x.ndim==2 else np.stack([x,x],1)
def norm(x,peak=1.0): return x/ (np.abs(x).max()+1e-9)*peak
# ---------- SFX ----------
def impact(dur=3.0,f0=42,sweep=90,big=1.0):
    t=t_(dur); ph=2*np.pi*np.cumsum(f0+sweep*np.exp(-t*14))/SR
    body=np.sin(ph)*np.exp(-t*(2.2/big)); body=np.tanh(body*1.8)
    click=lp(rng.standard_normal(len(t))*np.exp(-t*90),2500)*0.7
    thump=lp(rng.standard_normal(len(t))*np.exp(-t*18),300)*0.8
    x=norm(body+click+thump)
    return norm(reverb(x,wet=0.25,dur=2.8,decay=2.2,bright=2500))
def stinger(f=196,dur=3.5):
    t=t_(dur); x=np.zeros(len(t))
    for r,a,dk in [(1,1,1.6),(2.76,.6,2.4),(5.4,.4,3.5),(8.93,.25,5),(13.34,.15,7),(1.5,.3,1.2)]:
        x+=a*np.sin(2*np.pi*f*r*t+rng.random()*6)*np.exp(-t*dk)
    x*=np.minimum(1,t/0.004)
    return norm(reverb(echo(norm(x),0.23,0.4,5),wet=0.45,dur=3.5,decay=1.6))
def whoosh(dur=0.7,f1=300,f2=4000,peak=0.55,rev=False):
    t=t_(dur); n=rng.standard_normal(len(t))
    fc=f1*(f2/f1)**(t/dur); fc=np.where(t/dur<peak, fc, f2*(f1/f2)**((t/dur-peak)/(1-peak)) if False else fc)
    env=np.where(t<dur*peak,(t/(dur*peak))**2,np.exp(-(t-dur*peak)/(dur*(1-peak))*4))
    x=svf_sweep(n,fc,0.9)*env; L=x; R=np.roll(x,int(0.012*SR))
    out=norm(np.stack([L,R],1))
    out=norm(reverb(out,wet=0.2,dur=1.0,decay=5))
    return out[::-1] if rev else out
def riser(dur=2.0):
    t=t_(dur); n=rng.standard_normal(len(t)); fc=200*(9000/200)**(t/dur)
    x=svf_sweep(n,fc,0.6)*(t/dur)**2.5
    tone=np.sin(2*np.pi*np.cumsum(110*(4)**(t/dur))/SR)*(t/dur)**3*0.35
    return norm(st(x+tone))
def rip(dur=0.45):
    t=t_(dur); x=np.zeros(len(t))
    for _ in range(38):
        p=int(rng.random()*len(t)*0.9); g=int(rng.uniform(0.004,0.015)*SR)
        x[p:p+g]+=rng.standard_normal(g)*np.hanning(g)*rng.uniform(.3,1)
    return norm(st(bp(x,1200,6500)))
def crunch():
    t=t_(0.35); x=np.zeros(len(t))
    for _ in range(25):
        p=int(rng.random()*len(t)*0.6); g=int(rng.uniform(0.003,0.01)*SR)
        x[p:p+g]+=rng.standard_normal(g)*np.hanning(g)
    x=bp(x,250,3500)*np.exp(-t*7)
    return norm(st(x))
def stamp():
    t=t_(0.9); x=np.sin(2*np.pi*(70+60*np.exp(-t*40))*t)*np.exp(-t*12)+lp(rng.standard_normal(len(t))*np.exp(-t*120),4000)*0.6
    return norm(reverb(x,wet=0.2,dur=0.8,decay=6))
def tick():
    t=t_(0.25); x=np.sin(2*np.pi*1800*t)*np.exp(-t*60)+bp(rng.standard_normal(len(t)),2000,7000)*np.exp(-t*90)*0.5
    return norm(reverb(x,wet=0.3,dur=0.6,decay=6))
def shimmer(dur=3.0):
    t=t_(dur); x=np.zeros(len(t))
    for i,f in enumerate([1174.7,1396.9,1760,2349.3,1568,2093]):
        s=int(i*0.09*SR); tt=t[:len(t)-s]
        x[s:]+=np.sin(2*np.pi*f*tt)*np.exp(-tt*2.2)*0.5
    return norm(reverb(x,wet=0.6,dur=3,decay=1.5,bright=12000))
def rumble(dur=3.2):
    t=t_(dur); b=np.cumsum(rng.standard_normal(len(t))); b=hp(b,20); b=lp(b,180,4)
    env=np.minimum(1,(t/dur*1.6)**2)*np.where(t>dur-0.4,np.maximum(0,(dur-t)/0.4),1)
    hiss=bp(rng.standard_normal(len(t)),600,3000)*0.25*env
    return norm(st(norm(b)*env+hiss))
def heartbeat():
    t=t_(0.8); a=np.sin(2*np.pi*55*t)*np.exp(-t*22); s=int(0.24*SR)
    x=a.copy(); x[s:]+=0.7*a[:len(a)-s]
    return norm(st(lp(x,200)))
sfx=np.zeros((N+SR*6,2))
def put(x,at,db):
    x=st(x); i=int(at*SR); sfx[i:i+len(x)]+= x[:len(sfx)-i]*10**(db/20)
# timeline (seconds in source time)
put(impact(3.5,38,70),0.00,-10); 
put(rip(),2.27,-25)
put(whoosh(0.55),2.10,-17); put(impact(3,40,90),2.62,-9)
for tt in (4.18,4.55,4.90): put(crunch(),tt,-27)
put(whoosh(0.5,rev=True),4.85,-21)
put(impact(3.5,36,80),5.62,-8); put(echo(stinger(146.8),0.3,0.35,4),5.62,-24)
put(tick(),7.72,-25)
put(whoosh(0.6),9.15,-17); put(impact(2.5,48,60),9.75,-17)
put(riser(1.6),11.70,-24)
put(impact(4,34,90),13.31,-6); put(stinger(110),13.31,-20)
put(whoosh(0.55),15.0,-18)
put(whoosh(0.5,500,6000),16.9,-19); put(stamp(),17.36,-21)
put(impact(2.2,55,40),19.38,-19)
put(whoosh(0.6,rev=True),20.75,-19)
put(riser(1.0),23.25,-23)
put(impact(4.5,32,100),25.38,-4); put(stinger(92.5,4.5),25.38,-15)
put(whoosh(0.55),25.85,-18)
put(whoosh(0.45,500,6000),27.25,-19)
put(stamp(),28.72,-16)
put(impact(4,36,90),29.63,-7); put(echo(stinger(130.8),0.32,0.4,5),29.63,-20)
put(whoosh(0.6,rev=True),30.7,-19)
for tt in (33.25,34.36,35.45): put(tick(),tt,-24)
put(riser(0.75),36.7,-23); put(impact(3,40,80),37.44,-10)
put(whoosh(0.5),38.9,-21)
put(shimmer(),43.3,-17)
put(impact(3,44,70),44.5,-12)
put(whoosh(0.6),44.75,-16)
put(rumble(3.0),45.35,-12); put(impact(3.5,34,60),47.38,-9)
put(whoosh(0.6,rev=True),47.95,-19)
for k,tt in enumerate((49.1,49.95,50.75)): put(heartbeat(),tt,-17+k)
put(impact(3,44,60),51.92,-14)
put(impact(5,30,100),52.88,-4); put(echo(stinger(73.4,5),0.36,0.5,7),52.88,-14)
sfx=sfx[:N]
# ---------- MUSIC (original synthesis) ----------
t=np.arange(N)/SR
def note(n): return 440*2**((n-69)/12)
chords=[(0,[38,50,53,57]),(13.3,[34,46,50,53]),(26.2,[31,43,46,50]),(39.2,[33,45,49,52]),(45.3,[34,46,50,53]),(48.3,[38,50,53,56])]
pad=np.zeros((N,2))
for ci,(st0,notes) in enumerate(chords):
    en=chords[ci+1][0] if ci+1<len(chords) else D
    i0=int(max(0,st0-0.6)*SR); i1=min(N,int((en+0.6)*SR)); tt=t[i0:i1]-t[i0]; L=len(tt)
    env=np.minimum(1,tt/0.9)*np.minimum(1,(tt[-1]-tt)/0.9+1e-9)
    seg=np.zeros((L,2))
    for n in notes:
        for det,pan in ((-0.07,0.2),(0.07,0.8),(0,0.5)):
            f=note(n)*2**(det/12)
            w=signal.sawtooth(2*np.pi*f*tt+rng.random()*6)
            seg[:,0]+=w*(1-pan); seg[:,1]+=w*pan
    pad[i0:i1]+=seg*env[:,None]
# slow filter swell on pad (block-wise cutoff)
cut=350+500*(0.5+0.5*np.sin(2*np.pi*t/9.0))*np.clip(t/50,0.3,1)
out=np.zeros_like(pad); B=4800
for c in range(2):
    zi=None
    for b in range(0,N,B):
        sos=signal.butter(2,cut[b],'low',fs=SR,output='sos')
        if zi is None: zi=signal.sosfilt_zi(sos)*0
        out[b:b+B,c],zi=signal.sosfilt(sos,pad[b:b+B,c],zi=zi)
pad=norm(out)
sub=np.sin(2*np.pi*36.7*t)*(0.6+0.4*np.sin(2*np.pi*t/7)); sub=st(sub)*0.5
wind=np.stack([svf_sweep(rng.standard_normal(N)*0.6, 500+350*np.sin(2*np.pi*t/6.3)+250*np.sin(2*np.pi*t/2.1),1.6) for _ in range(2)],1)
wind=norm(wind)*0.35
eerie=np.sin(2*np.pi*note(74)*t+3*np.sin(2*np.pi*5*t)*0.02)*np.clip((t-23)/4,0,1)*(t<51.1)*0.10
eerie=st(eerie)
pulse=np.zeros(N)
bt=36.0
while bt<45.2:
    k=int(bt*SR); h=heartbeat()[:,0]; pulse[k:k+len(h)]+=h[:N-k]*0.5; bt+=0.95-0.25*(bt-36)/9
music=pad*0.55+sub+wind+eerie+st(pulse)
# intensity automation
gain=np.interp(t,[0,5,13,13.3,24,26,39,45,48.3,51.0,51.12,51.92,52.88,53.5,54.27],[0.75,0.8,0.9,0.9,1.0,1.0,1.05,1.2,0.8,0.9,0.0,0.15,1.0,0.6,0.0])
# dramatic silences
for a,b in ((12.84,13.31),(24.25,24.62),(51.12,51.92)):
    m=(t>=a)&(t<b); gain[m]*=0.08
music*=gain[:,None]
# sidechain duck under voice
env=np.abs(voice); env=lp(env,8); env=env/env.max()
duck=1-0.55*np.clip(env*4,0,1); duck=lp(duck,4)
music*=duck[:,None]
music=norm(music)*10**(-12.5/20)
mix=st(voice)+music+sfx
sf.write(W+'/audio/music.wav',music,SR,subtype='PCM_24'); sf.write(W+'/audio/sfx.wav',sfx,SR,subtype='PCM_24')
sf.write(W+'/audio/mix_raw.wav',mix/max(1,np.abs(mix).max()/0.98),SR,subtype='FLOAT')
print('peak',np.abs(mix).max())
