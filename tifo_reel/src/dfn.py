import numpy as np, onnxruntime as ort, subprocess
from scipy.io import wavfile
raw=subprocess.run("ffmpeg -v error -i w/src.mp4 -vn -ac 1 -ar 48000 -f f32le -".split(),capture_output=True).stdout
x=np.frombuffer(raw,np.float32).copy(); n0=len(x)
aux=np.fromfile("m/dfn.bin","<f4"); F=aux[:481*32].reshape(481,32); I=aux[481*32:2*481*32].reshape(32,481); W=aux[-960:]
xp=np.concatenate([np.zeros(480,np.float32),x,np.zeros(1920,np.float32)]); T=(len(xp)-960)//480+1
fr=np.stack([xp[i*480:i*480+960]*W for i in range(T)]); S=np.fft.rfft(fr,axis=1)/960
P=np.abs(S)**2@F if F.sum(0).max()<1.01 else (np.abs(S)**2@F)/F.sum(0)
E=10*np.log10(P+1e-10); a=.99; st=np.linspace(-60,-90,32); fe=np.zeros_like(E)
for t in range(T): st=E[t]*(1-a)+st*a; fe[t]=(E[t]-st)/40
su=np.linspace(.001,.0001,96); fs=np.zeros((T,96),complex)
for t in range(T): su=np.abs(S[t,:96])*(1-a)+su*a; fs[t]=S[t,:96]/np.sqrt(su)
s=ort.InferenceSession("m/dfn.onnx",providers=["CPUExecutionProvider"])
m,c=s.run(None,{"feat_erb":fe[None,None].astype("f4"),"feat_spec":np.stack([fs.real,fs.imag])[None].astype("f4")})
G=m[0,0]@I; C=c[0,...,0]+1j*c[0,...,1]
O=S*G; pad=np.pad(S[:,:96],((2,2),(0,0)))
O[:,:96]=sum(C[i]*pad[i:i+T] for i in range(5))
lim=10**(-26/20); O=O*(1-lim)+S*lim
y=np.zeros(len(xp)); f=np.fft.irfft(O*960,axis=1)*W
for i in range(T): y[i*480:i*480+960]+=f[i]
y=y[480:480+n0]
def rms(v): 
    k=v[:len(v)//2400*2400].reshape(-1,2400); r=20*np.log10(np.sqrt((k**2).mean(1))+1e-9); return np.percentile(r,[2,5,10,50,90]).round(1)
print("in ",rms(x)); print("out",rms(y)); print("corr",np.corrcoef(x,y)[0,1], "erbsum",F.sum(0)[:3], "mask mean",m.mean())
wavfile.write("a/den.wav",48000,y.astype("f4"))
