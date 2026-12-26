# find speech/gap structure at fine resolution
import soundfile as sf,numpy as np,subprocess
subprocess.run('ffmpeg -v error -y -i in/c.mp4 -af "highpass=f=75,afftdn=nr=14:nf=-48:tn=1" -ac 1 -ar 48000 vclean.wav',shell=True)
a,sr=sf.read("vclean.wav"); h=480
e=np.array([20*np.log10(np.sqrt((a[i:i+h]**2).mean())+1e-9) for i in range(0,len(a)-h,h)])
print("pct",np.percentile(e,[2,5,10,20,50,80,95]).round(1))
th=-42
import itertools
t=0
for k,g in itertools.groupby(e<th):
  n=len(list(g))
  if k and n>=9: print(f"{t/100:.2f}-{(t+n)/100:.2f} ({n*10}ms)",end=" ")
  t+=n
