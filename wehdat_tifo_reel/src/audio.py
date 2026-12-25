import numpy as np,soundfile as sf,mido,subprocess,json,sys
from timeline import mp,segs
from scipy.signal import butter,sosfiltfilt
sr=48000; END=sum(b-a for a,b in segs)+1.2
R=mp(18.80); C=mp(31.54); L=(C-R)/6; T0=R-9*L   # bars: reveal on bar 9, climax on bar 15
print('R',R,'C',C,'bar',L,'bpm',240/L,'T0',T0,'END',END)
json.dump([R,C,L,T0,END],open('cues.json','w'))
ev=[]  # (t,dur,ch,note,vel)
def n(t,d,c,p,v): 
    if t+d>0: ev.append((max(0,t),d,c,p,int(v)))
prog={0:48,1:0,2:42,3:44,4:52,5:116,6:45,7:60}
ch={'Dm':[50,57,62,65],'Bb':[46,58,62,65],'F':[53,57,60,65],'C':[48,55,60,64],'Gm':[43,55,58,62],'A':[45,57,61,64]}
P=['Dm','Dm','Bb','Bb','Dm','Dm','Gm','Gm','A', 'Dm','Bb','F','C','Gm','A', 'Dm','Bb','F','C','Dm','Dm','Dm']
rng=np.random.default_rng(4)
for b,k in enumerate(P):
    t=T0+b*L; c=ch[k]; e=L/8
    if t>END: break
    lvl=.45+.25*(b/9) if b<9 else (.72+.04*(b-9) if b<15 else (1.0 if b<18 else .7-.12*(b-18)))
    for p in c[:3]: n(t,L*1.02,0,p,70*lvl)
    if b>=9: n(t,L*1.02,0,c[3]+12,58*lvl)
    if b<9:   # tension: tremolo + sparse piano
        n(t,L,3,c[1]+12,38+3*b)
        for i in ([0,3,6] if b%2==0 else [0,3]): n(t+i*e+rng.uniform(0,.008),e*3,1,c[(i//3)%4]+12,44+2*b)
        if b in(1,3,5,7): n(t+L*.75,e*2,5,45,34)
    if 9<=b<19:   # ostinato
        pat=[0,2,1,2,3,2,1,2]
        for i in range(8): n(t+i*e+rng.uniform(0,.006),e*1.6,1,c[pat[i]]+12,(50 if i%4 else 62)*lvl); n(t+i*e,e*.8,6,c[pat[i]],52*lvl)
        for i,v in((0,70),(3,44),(4,58),(6,40)): n(t+i*e,e*2,5,45 if i else 41,v*lvl)
    if 15<=b<18:
        for p in c[1:]: n(t,L*1.03,4,p,58)
        n(t,L,7,c[1],46)
mel=[(9,0,74,1),(10,0,77,.5),(10,.5,74,.5),(11,0,72,1),(12,0,76,.5),(12,.5,72,.5),(13,0,74,1),(14,0,73,1),(15,0,81,.75),(15,.75,79,.25),(16,0,77,1),(17,0,76,.5),(17,.5,77,.5),(18,0,74,1),(19,0,74,1.5)]
for b,o,p,d in mel: n(T0+(b+o)*L,d*L*1.02,2,p-12,(66 if b<15 else 80 if b<18 else 58))
m=mido.MidiFile(ticks_per_beat=960); tr=mido.MidiTrack(); m.tracks.append(tr); tr.append(mido.MetaMessage('set_tempo',tempo=500000)); tk=1920
for c,p in prog.items(): tr.append(mido.Message('program_change',channel=c,program=p)); tr.append(mido.Message('control_change',channel=c,control=91,value=75)); tr.append(mido.Message('control_change',channel=c,control=10,value=[50,70,58,80,64,64,44,76][c]))
q=[]
for t,d,c,p,v in ev: q+=[(int(t*tk),1,c,p,v),(int((t+d)*tk),0,c,p,0)]
last=0
for t,o,c,p,v in sorted(q): tr.append(mido.Message('note_on' if o else 'note_off',channel=c,note=p,velocity=v,time=t-last)); last=t
m.save('m.mid')
subprocess.run('fluidsynth -ni -g 0.6 -r 48000 -R 1 -C 0 -F m.wav /usr/share/sounds/sf2/FluidR3_GM.sf2 m.mid >/dev/null 2>&1',shell=True,check=True)
N=int(END*sr)
def fit(x,n=N): x=x[:n]; return np.pad(x,((0,n-len(x)),(0,0)))
mu=fit(sf.read('m.wav')[0]); mu=sosfiltfilt(butter(2,70,'hp',fs=sr,output='sos'),mu,axis=0)
f=butter(1,[1200,4200],'bp',fs=sr,output='sos'); mu=mu-.35*sosfiltfilt(f,mu,axis=0)  # carve speech band
t=np.arange(N)/sr; mu*=(np.clip(t/.25,0,1)*np.clip((END-t)/1.3,0,1)**1.2)[:,None]
subprocess.run('ffmpeg -v error -y -i v_cut.wav -af "highpass=f=80,equalizer=f=250:t=q:w=1.0:g=-2,equalizer=f=3200:t=q:w=1.2:g=2.5,equalizer=f=9500:t=q:w=1:g=1.5,deesser=i=0.35:m=0.5:f=0.5,acompressor=threshold=-24dB:ratio=3:attack=8:release=140:makeup=4,acompressor=threshold=-12dB:ratio=4:attack=2:release=60,loudnorm=I=-17:TP=-2:LRA=7" -ar 48000 v_proc.wav',shell=True,check=True)
v=sf.read('v_proc.wav')[0]; v=v if v.ndim==1 else v[:,0]; v=np.pad(v,(0,max(0,N-len(v))))[:N]
def lufs(x):
    sf.write('t.wav',x,sr); o=subprocess.run('ffmpeg -hide_banner -i t.wav -af ebur128 -f null -',shell=True,capture_output=True,text=True).stderr
    return float(o.split('Summary')[1].split('I:')[1].split('LUFS')[0])
vv=np.stack([v,v],1); LV=lufs(vv)
env=np.convolve(np.abs(v),np.ones(4800)/4800,'same'); env/=np.percentile(env,90); duck=1-.38*np.convolve(np.clip(env*1.6,0,1),np.ones(9600)/9600,'same')
mu*=duck[:,None]; mu*=10**((LV-18.5-lufs(mu))/20)
sh=[]
import scipy.signal as ss
subprocess.run('ffmpeg -v error -y -i ../sfx/170229_3133582.mp3 -ac 1 -ar 48000 sh.wav',shell=True)
s=sf.read('sh.wav')[0]; on=np.argmax(np.abs(s)>.25*np.abs(s).max()); s=s[max(0,on-240):]; s=s/np.abs(s).max(); s[-480:]*=np.linspace(1,0,480)
fx=np.zeros((N,2)); vp=np.percentile(np.abs(v),99.5)
for tt in json.load(open('shutter.json')):
    i=int(tt*sr); e=s[:N-i]; fx[i:i+len(e)]+=e[:,None]*vp*.42
for nme,x in(('voice',vv),('music',mu)): print(nme,lufs(x),'peak',20*np.log10(np.abs(x).max()))
print('shutter peak dB',20*np.log10(np.abs(fx).max()+1e-9),'voice p99.5',20*np.log10(vp))
sf.write('mix_raw.wav',vv+mu+fx,sr); sf.write('mu.wav',mu,sr); sf.write('fx.wav',fx,sr)
subprocess.run('ffmpeg -v error -y -i mix_raw.wav -af "volume=0dB,alimiter=limit=0.84:level=false" mix.wav',shell=True,check=True); print('mix',lufs(sf.read('mix.wav')[0]))
